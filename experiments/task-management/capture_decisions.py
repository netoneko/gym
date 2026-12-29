"""Replay actual first-decision token prefixes through the local /points service."""
import argparse
import fcntl
import hashlib
from itertools import islice
import json
from pathlib import Path
import shutil
import struct
import sys
import time
import urllib.error
import urllib.request

import numpy as np

from episode import RUNS, SEEDS, http, manifest, payload, wait_memory, write_json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tool-activations' / 'bonsai'))
from states import Reader, WATCH

SERVER = 'http://127.0.0.1:18472'
SITES = [f'l_out-{i}' for i in range(32)] + ['ffn-20', 'attn-16', 'attn-28']
CLOSE = 248069
OPEN = 248068
PREFIXES = (0, 4, 8, 16, 32, 'after')


def emitted(row):
    return row['requests'][0]['response']['choices'][0]['logprobs']['content']


def token_text(token):
    return bytes(token['bytes']) if token.get('bytes') is not None else token['token'].encode()


def decisions(tokens, unfinished=''):
    """Lengths of captured prefixes, excluding acting and forced closing tokens."""
    close = next((i for i, t in enumerate(tokens) if t['id'] == CLOSE), None)
    if close is None:
        # An unclosed response can contain ordinary text. Use only the prefix
        # confirmed by the server's reasoning field in that case.
        end = (unfinished or '').encode().strip()
        prefix = b''
        thinking = 0
        for token in tokens:
            if token['id'] in (248058, 248046):
                break
            prefix += token_text(token)
            if not end or not end.startswith(prefix.lstrip()):
                break
            thinking += 1
    else:
        thinking = close
    while thinking and token_text(tokens[thinking - 1]).isspace():
        thinking -= 1
    points = {0: 0, **{n: n for n in PREFIXES[1:-1] if n <= thinking and n < len(tokens)}}
    if close is not None:
        after = close + 1
        while after < len(tokens) and token_text(tokens[after]).isspace():
            after += 1
        if after < len(tokens):
            points['after'] = after
    return points


def digest(ids):
    return hashlib.sha256(struct.pack(f'<{len(ids)}i', *ids)).hexdigest()


def prompt_ids(rows, path):
    if path.exists():
        saved = json.loads(path.read_text())
        ids, expected = saved['ids'], saved['sha256']
        if digest(ids) != expected:
            raise ValueError(f'bad prompt digest {path.name}')
    else:
        rendered = json.loads(http('/apply-template', dict(payload(rows[0]['first_messages']), add_generation_prompt=True)))['prompt']
        ids = json.loads(http('/tokenize', dict(content=rendered, parse_special=True, add_special=False)))['tokens']
        if OPEN not in ids[-3:]:
            raise ValueError(f'rendered prompt has no final open think: {path.name}')
        write_json(path, dict(prompt=rendered, ids=ids, sha256=digest(ids)))
    if any(row['requests'][0]['response']['usage']['prompt_tokens'] != len(ids) for row in rows):
        raise ValueError(f'prompt token count disagrees with actor for {path.name}')
    return ids


def sequences(phase, directory):
    for variant in manifest():
        if variant['split'] != phase:
            continue
        task = variant['id']
        rows = [json.loads((RUNS / 'episodes' / f'{task}-{seed}.json').read_text()) for seed in SEEDS]
        if not all(r['complete'] for r in rows):
            raise ValueError(f'incomplete episodes for {task}')
        if any(r['first_messages'] != rows[0]['first_messages'] for r in rows):
            raise ValueError(f'first history differs across seeds for {task}')
        base = prompt_ids(rows, directory / f'{task}.prompt.json')
        for row in rows:
            tokens = emitted(row)
            reply = row['requests'][0]['response']['choices'][0]['message']
            points = decisions(tokens, reply.get('reasoning_content'))
            ids = base + [t['id'] for t in tokens[:max(points.values())]]
            marks = sorted({len(base) + n for n in points.values()})
            if len(ids) > 4096:
                raise ValueError('capture context exceeded')
            key = f"{task}-{row['seed']}"
            yield ids, marks, key, points, tokens


def binary_batch(batch):
    return b''.join(struct.pack(f'<{2 + len(ids) + len(marks)}I', len(ids), *ids, len(marks), *marks)
                    for ids, marks, *_ in batch)


def download(data, output):
    temp = output.with_suffix('.tmp')
    space = shutil.disk_usage(RUNS).free
    if space < 1024 ** 3:
        raise RuntimeError('insufficient free disk for capture and verification')
    # Do not repeat incomplete captures silently. Only the documented 503 retries.
    req = urllib.request.Request(SERVER + '/points', data=data, headers={'Content-Type': 'application/octet-stream'})
    for attempt in range(6):
        wait_memory(6 * 1024 * 1024)
        try:
            with urllib.request.urlopen(req, timeout=360) as response, temp.open('wb') as stream:
                shutil.copyfileobj(response, stream, length=1024 * 1024)
            temp.replace(output)
            return
        except urllib.error.HTTPError as exc:
            print(f'capture HTTP {exc.code} on attempt {attempt + 1}', file=sys.stderr, flush=True)
            if exc.code != 503 or attempt == 5:
                raise
            time.sleep(30)


def parity(point, next_token):
    actor = next_token.get('top_logprobs') or []
    if not actor:
        return {}
    ref = actor[0]
    both = {i: v for i, v in point['top']}
    both.update({WATCH[0]: point['call'], WATCH[1]: point['end']})
    common = [a for a in actor[1:] if a['id'] in both]
    return dict(argmax=ref['id'] == point['top'][0][0],
                diffs=[[a['id'], a['logprob'] - ref['logprob'], both[a['id']] - both[ref['id']]]
                       for a in common] if ref['id'] in both else [])


def residual_error(hooks):
    error = 0.
    for layer in range(32):
        out, mid, ffn = (hooks[f'{site}-{layer}'] for site in ('l_out', 'mid', 'ffn'))
        scale = max(float(np.abs(out).max()), 1e-9)
        error = max(error, float(np.abs(out - mid - ffn).max()) / scale)
        if layer:
            prior, attention = hooks[f'l_out-{layer - 1}'], hooks[f'attn-{layer}']
            error = max(error, float(np.abs(mid - attention - prior).max()) / scale)
    return error


def convert(batch, raw, output):
    index, vectors = [], []
    reader = Reader(raw)
    with reader.f:
        if (reader.width, reader.watched, reader.trials, reader.generate) != (4096, 2, 0, 0):
            raise ValueError('unexpected capture format')
        stream = reader.captured()
        for ids, marks, key, points, tokens in batch:
            by_length = {}
            for n in marks:
                point = next(stream)
                if (point['tokens'], point['last']) != (n, ids[n - 1]):
                    raise ValueError(f'misaligned capture for {key} at position {n}')
                by_length[n] = point
            base = marks[0]
            for label, offset in points.items():
                replay = by_length[base + offset]
                hooks = replay['hooks']
                record = {k: v for k, v in replay.items() if k != 'hooks'}
                lead = points['after'] - offset if 'after' in points else None
                values = np.stack([hooks[s] for s in SITES])
                if not np.isfinite(values).all() or values.shape != (len(SITES), 4096):
                    raise ValueError(f'invalid capture for {key}, {label}')
                index.append(dict(key=key, point=label, thinking_offset=offset, lead_tokens=lead,
                                  token_digest=digest(ids[:base + offset]), **record,
                                  state_sha256=hashlib.sha256(values.tobytes()).hexdigest(),
                                  residual_error=residual_error(hooks), parity=parity(replay, tokens[offset])))
                vectors.append(values)
        if next(stream, None) is not None or reader.f.read(1):
            raise ValueError('extra capture records')
    np.save(output.with_suffix('.npy'), np.stack(vectors))
    write_json(output.with_suffix('.json'), index)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('phase', choices=['fit', 'test'])
    ap.add_argument('--batch', type=int, default=15)
    args = ap.parse_args()
    if not 1 <= args.batch <= 24:
        ap.error('batch must be 1–24 sequences')
    directory = RUNS / f'capture-{args.phase}'
    directory.mkdir(exist_ok=True)
    with (RUNS / 'server.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        source = sequences(args.phase, directory)
        number = 0
        while batch := list(islice(source, args.batch)):
            start = time.monotonic()
            output = directory / f'points-{number:03d}'
            raw, inp = output.with_suffix('.bin'), output.with_suffix('.ids')
            data = binary_batch(batch)
            if not raw.exists():
                projected = sum(len(marks) for _, marks, *_ in batch) * 2_750_000
                used = sum(f.stat().st_size for f in RUNS.rglob('*') if f.is_file())
                if used + projected > 14_000_000_000:
                    raise RuntimeError('capture would exceed the experiment disk budget')
            if inp.exists() and inp.read_bytes() != data:
                raise ValueError('batch payload changed across resume')
            inp.write_bytes(data)
            if not raw.exists():
                download(data, raw)
            if not output.with_suffix('.json').exists() or not output.with_suffix('.npy').exists():
                convert(batch, raw, output)
            print(json.dumps(dict(batch=number, sequences=len(batch), bytes=raw.stat().st_size,
                                  seconds=time.monotonic() - start)), flush=True)
            number += 1


if __name__ == '__main__':
    main()
