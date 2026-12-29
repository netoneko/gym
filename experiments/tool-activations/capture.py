"""Run via record.sh. Each prompt gets a fresh CPU context."""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from build import build


WIDTHS = {f'{hook}-{i}': width for i in range(26)
          for hook, width in [('l_out', 3072), ('ffn_inp', 3072),
                              ('ffn_out', 3072), ('kqv_out', 4096)]}
DECODE_ERROR = re.compile(
    rb'failed to (decode|process)|decode (error|failed)|error (in|during) decode|llama_decode:.*(failed|error)',
    re.I)


def select(rows):
    # One observation per task. Keep the earliest eligible round.
    tasks = {}
    for row in rows:
        tasks.setdefault(row['task'], row)
    return list(tasks.values())


def validate(lines):
    expected = dict(WIDTHS, probe_stats=5)
    data = {}
    for line in lines:
        row = json.loads(line)
        name, values = row['name'], row['values']
        if name not in expected or len(values) != expected.pop(name) or not all(map(math.isfinite, values)):
            raise ValueError(f'unexpected, duplicate or invalid row: {name}')
        data[name] = values
    if expected:
        raise ValueError(f'missing hooks {list(expected)}')
    return data



def read_capture(src):
    header = json.loads(next(src))
    if header['count'] <= 0:
        raise ValueError('empty capture')
    for _ in range(header['count']):
        row = json.loads(next(src))
        if row['mode'] != header['mode'] or set(row['hooks']) != WIDTHS.keys():
            raise ValueError('invalid capture row')
        if any(len(row['hooks'][name]) != width for name, width in WIDTHS.items()):
            raise ValueError('invalid capture width')
        yield row
    if json.loads(next(src)) != {'complete': header['count']} or src.read():
        raise ValueError('invalid capture footer')

def wait_for_memory():
    while True:
        output = subprocess.check_output(['free', '-m'], text=True)
        available = int(next(line for line in output.splitlines() if line.startswith('Mem:')).split()[-1])
        if available >= 5120:
            return available
        print(f'Waiting for 5120 MiB available, found {available} MiB', file=sys.stderr, flush=True)
        time.sleep(15)


def probe(gym, model, row):
    available = wait_for_memory()
    start = time.monotonic()
    p = subprocess.run([gym, 'probe', model, row['prompt']], capture_output=True,
                       env=dict(os.environ, GYM_PROBE_TOOLS='1'))
    sys.stderr.buffer.write(p.stderr)
    p.check_returncode()
    if DECODE_ERROR.search(p.stderr):
        raise RuntimeError('decode failed')
    hooks = validate(p.stdout.splitlines())
    tokens, last, best, call, end = hooks.pop('probe_stats')
    expected_last = {'decision': 8, 'args': 32, 'name': 9}[row['mode']]
    if last != expected_last or not 0 < tokens <= 512:
        raise ValueError(f"invalid token boundary for {row['mode']}: {last}, length {tokens}")
    stats = dict(tokens=int(tokens), last=int(last), best=int(best), call=call, end=end)
    measurement = dict(available_mib=available, wall_s=time.monotonic()-start)
    return hooks, stats, measurement


def main(gym, model, root, mode):
    root = Path(root)
    rows = select(build(root, mode))
    manifest_hash = hashlib.sha256((root / 'manifest.json').read_bytes()).hexdigest()
    print(json.dumps(dict(count=len(rows), mode=mode, manifest_sha256=manifest_hash,
                          gym_sha256=hashlib.sha256(Path(gym).read_bytes()).hexdigest())), flush=True)
    for i, row in enumerate(rows):
        print(row['run'], row['task'], file=sys.stderr, flush=True)
        row['hooks'], row['stats'], row['measurement'] = probe(gym, model, row)
        if i < 3:
            hooks, stats, measurement = probe(gym, model, row)
            if hooks != row['hooks'] or stats != row['stats']:
                raise ValueError(f"nondeterministic capture for {row['task']}")
            row['repeated'] = measurement
        print(json.dumps(row, separators=(',', ':'), allow_nan=False), flush=True)
    print(json.dumps({'complete': len(rows)}))


if __name__ == '__main__':
    main(*sys.argv[1:])
