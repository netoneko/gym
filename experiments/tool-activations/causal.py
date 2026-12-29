"""Signed l_out-12 intervention on the original decision holdout."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

from analyze import PRESPECIFIED, split
from capture import DECODE_ERROR, read_capture, wait_for_memory

SHAMS = 4
THREADS = 4


def trials(train):
    states = [np.asarray(r['hooks'][PRESPECIFIED]) for r in train]
    means = [np.mean([state for r, state in zip(train, states) if r['label'] == y], axis=0)
             for y in (0, 1)]
    direction = (means[1] - means[0]) * .25
    norm = np.linalg.norm(direction)
    if not np.isfinite(norm) or norm <= 0:
        raise ValueError('invalid trained direction')
    rng = np.random.default_rng(2512)
    controls = rng.normal(size=(SHAMS, direction.size))
    controls *= norm / np.linalg.norm(controls, axis=1, keepdims=True)
    shams = [f'random-{i+1}' for i in range(SHAMS)]
    names = ['zero'] + [f'{name}{sign}' for name in ['fit', *shams] for sign in ['+', '-']]
    signed = np.stack([np.zeros_like(direction)] + [x*s for x in [direction, *controls] for s in [1, -1]])
    return names, signed.astype('<f4')


def held_out(test):
    positives = [row for row in test if row['label'] == 1]
    if len(positives) != 2:
        raise ValueError('expected the original decision holdout')
    mean_length = np.mean([row['stats']['tokens'] for row in positives])
    negative = min((row for row in test if row['label'] == 0),
                   key=lambda row: (abs(row['stats']['tokens']-mean_length), row['task']))
    return [*positives, negative]


def main(gym, model, capture_path, delta_path):
    with open(capture_path) as src:
        rows = [dict(task=r['task'], label=r['label'], mode=r['mode'], hooks={
            PRESPECIFIED: r['hooks'][PRESPECIFIED]}, prompt=r['prompt'], stats=r['stats'])
            for r in read_capture(src)]
    if any(r['mode'] != 'decision' for r in rows):
        raise ValueError('expected decision capture')
    train, test = split(rows)
    conditions, deltas = trials(train)
    # The binary file is a little-endian F32 array, one row per condition.
    Path(delta_path).write_bytes(deltas.tobytes())
    print(json.dumps(dict(width=deltas.shape[1], layer=PRESPECIFIED, trials=conditions,
                          train=[r['task'] for r in train], seed=2512, threads=THREADS,
                          delta_sha256=hashlib.sha256(deltas.tobytes()).hexdigest(),
                          gym_sha256=hashlib.sha256(Path(gym).read_bytes()).hexdigest(),
                          norms=np.linalg.norm(deltas.astype(float), axis=1).tolist())), flush=True)
    for r in held_out(test):
        print(r['task'], file=sys.stderr, flush=True)
        available = wait_for_memory()
        start = time.monotonic()
        child = subprocess.run([gym, 'probe-gaps', model, r['prompt'], delta_path],
                               capture_output=True)
        sys.stderr.buffer.write(child.stderr)
        child.check_returncode()
        if DECODE_ERROR.search(child.stderr):
            raise RuntimeError('decode failed')
        measured = [json.loads(line) for line in child.stdout.splitlines()]
        if len(measured) != len(conditions):
            raise ValueError('missing intervention trials')
        gaps = [trial['call'] - trial['end'] for trial in measured]
        original_gap = r['stats']['call'] - r['stats']['end']
        if not np.all(np.isfinite(gaps)) or abs(gaps[0]-original_gap) > .01:
            raise ValueError(f"{r['task']}: baseline gap mismatch: {gaps[0]} vs {original_gap}")
        print(json.dumps(dict(task=r['task'], label=r['label'], available_mib=available,
                              wall_s=time.monotonic()-start, original_gap=original_gap,
                              logits=dict(zip(conditions, measured)), gaps=dict(zip(conditions, gaps)))),
              flush=True)
    print(json.dumps({'complete': 3}))


if __name__ == '__main__':
    main(*sys.argv[1:])
