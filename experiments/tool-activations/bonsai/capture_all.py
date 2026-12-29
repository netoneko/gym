"""capture_all.py RUNS OUT: states of every row, one file a mode, arm and point, and the rows beside them."""
from collections import defaultdict
import json
from pathlib import Path
import sys

from prompts import build
from states import remote

root, out = map(Path, sys.argv[1:])
groups = defaultdict(list)
for row in build(root):
    groups[f"{row['mode']}-{row['arm'] if row['mode'] == 'decision' else 'both'}-{row['point']}"].append(row)
for name, rows in groups.items():
    if name == 'decision-bash-before':
        rows += [dict(r, repeat=True) for r in rows[:3]]
    (out / f'{name}.rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
    remote('cap WATCH', [r['prompt'] for r in rows], out / f'{name}.states')
    print(name, len(rows), flush=True)
print('CAPTURE-DONE', flush=True)
