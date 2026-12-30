"""The model's own side of a finished run: its state and its odds at two points of every turn, from the log.

    replay.py plan OUT RUN.jsonl ...     needs the server the runs used (GYM_SERVER): template and tokens only, no generation
    replay.py capture OUT                needs bonsai/capture on the GPU machine (ACT_SSH, ACT_MODEL, ACT_VARIANT), and the server's memory free

`start`: the end of the prompt, before the turn's first token. `after`: thinking is closed, the next token is a call or an answer.
Requests extend each other until the history is compacted, so a run needs one pass per stretch.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import urllib.request

import numpy as np

from turns import read

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tool-activations' / 'bonsai'))
from states import HOST, MODEL, Reader, VARIANT, WATCH

SERVER = os.environ.get('GYM_SERVER', 'http://192.168.1.183:8080')
SITES = ('l_out-15', 'l_out-19', 'l_out-23', 'l_out-31')
CLOSE = 248069


def ask(path, body):
    request = urllib.request.Request(SERVER + path, json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=60) as f:
        return json.load(f)


def tokens(request, reply=None):
    body = {k: v for k, v in request.items() if k in ('messages', 'tools', 'tool_choice')}
    text = ask('/apply-template', body)['prompt']
    if reply is not None:
        text += (reply.get('reasoning_content') or '').strip() + '\n</think>\n\n'
    return ask('/tokenize', dict(content=text, parse_special=True, add_special=False))['tokens']


def plan(out, paths):
    sequences = []
    for path in paths:
        run = Path(path).parent.name + '/' + Path(path).name.split('.')[0]
        ids, points = [], []
        turns = [r for r in read(path) if r['kind'] == 'turn' and r['response'].get('choices')]
        with ThreadPoolExecutor(8) as pool:
            starts = list(pool.map(lambda r: tokens(r['request']), turns))
            afters = list(pool.map(lambda r: tokens(r['request'], r['response']['choices'][0]['message']), turns))
        for number, (r, start, after) in enumerate(zip(turns, starts, afters), 1):
            counted = r['response']['usage']['prompt_tokens']
            if len(start) != counted:
                print(f'{run} turn {number}: {len(start)} tokens here, {counted} in the run')
            if after[:len(start)] != start:
                raise ValueError(f'{run} turn {number}: the reply does not extend its prompt')
            if start[:len(ids)] != ids:   # a new stretch
                if ids:
                    sequences.append(dict(run=run, ids=ids, points=points))
                points = []
            ids = after
            points += [dict(turn=number, point='start', at=len(start)), dict(turn=number, point='after', at=len(after))]
        sequences.append(dict(run=run, ids=ids, points=points))
        print(run, number, 'turns')
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / 'plan.json').write_text(json.dumps(sequences))
    print(len(sequences), 'passes,', sum(len(s['ids']) for s in sequences), 'tokens,', sum(len(s['points']) for s in sequences), 'points')


def capture(out):
    out = Path(out)
    sequences = json.loads((out / 'plan.json').read_text())
    data = b''.join(struct.pack(f"<{2 + len(s['ids']) + len(s['points'])}I", len(s['ids']), *s['ids'], len(s['points']), *(p['at'] for p in s['points'])) for s in sequences)
    lib = f'/opt/llama-hip/variants/{VARIANT}:/opt/llama-hip:/opt/hip/lib'
    command = (f"LD_LIBRARY_PATH={lib} CAPTURE_CTX=12288 CAPTURE_SITES={','.join(SITES)} "
               f"/root/act/capture-long {MODEL} points {','.join(map(str, WATCH))} 2>/tmp/act.err")
    with (out / 'states.bin').open('wb') as f:
        subprocess.run([*HOST, command], input=data, stdout=f, stderr=subprocess.DEVNULL, check=False)
    index, states = [], []
    stream = Reader(out / 'states.bin').captured()
    for s in sequences:
        for p in s['points']:
            got = next(stream)
            if (got['tokens'], got['last']) != (p['at'], s['ids'][p['at'] - 1]):
                raise ValueError(f"misaligned at {s['run']} {p}")
            states.append(np.stack([got['hooks'][name] for name in SITES]))
            index.append(dict(run=s['run'], **p, call=got['call'], end=got['end'], margin=got['margin'], top=got['top']))
    np.save(out / 'states.npy', np.stack(states).astype(np.float16))
    (out / 'index.json').write_text(json.dumps(index))
    print(len(index), 'points')


if __name__ == '__main__':
    dict(plan=plan, capture=lambda out, _: capture(out))[sys.argv[1]](sys.argv[2], sys.argv[3:])
