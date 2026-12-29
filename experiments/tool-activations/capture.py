"""Run via record.sh. Each prompt gets a fresh CPU context."""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

from build import build


def select(rows):
    # One observation per task. Keep the earliest eligible round.
    tasks = {}
    for r in rows:
        tasks.setdefault(r['task'], r)
    return list(tasks.values())


def validate(lines):
    expected = {f'{hook}-{i}': width for i in range(26)
                for hook, width in [('l_out', 3072), ('ffn_inp', 3072),
                                    ('ffn_out', 3072), ('kqv_out', 4096)]}
    data = {}
    for line in lines:
        row = json.loads(line)
        k, v = row['name'], row['values']
        if len(v) != expected.pop(k) or not all(map(math.isfinite, v)):
            raise ValueError(k)
        data[k] = v
    if expected:
        raise ValueError(f'missing hooks {list(expected)}')
    return data


def main(gym, model, root, mode):
    rows = select(build(Path(root), mode))
    print(json.dumps(dict(count=len(rows), mode=mode,
                          gym_sha256=hashlib.sha256(Path(gym).read_bytes()).hexdigest())), flush=True)
    for row in rows:
        print(row['run'], row['task'], file=sys.stderr, flush=True)
        p = subprocess.run([gym, 'probe', model, row['prompt']], capture_output=True,
                           env=dict(os.environ, GYM_PROBE_TOOLS='1'))
        sys.stderr.buffer.write(p.stderr)
        p.check_returncode()
        if re.search(rb'failed to (decode|process)|decode (error|failed)|error (in|during) decode|llama_decode:.*(failed|error)', p.stderr, re.I):
            raise RuntimeError('decode failed')
        row['hooks'] = validate(p.stdout.splitlines())
        print(json.dumps(row, separators=(',', ':'), allow_nan=False), flush=True)
    print(json.dumps({'complete': len(rows)}))


if __name__ == '__main__':
    main(*sys.argv[1:])
