"""prompts_only.py REPLAY OUT: keep only the ends of prompts of a replay plan. The same tokens in the same order, fewer stops, so more layers fit."""
import json, sys
from pathlib import Path
src, out = map(Path, sys.argv[1:]); out.mkdir(parents=True, exist_ok=True)
pending, fresh, first, n = [], True, False, 0
with (out / 'replay-input.jsonl').open('x') as ri, (out / 'replay-index.jsonl').open('x') as ix:
    for a, b in zip(open(src / 'replay-input.jsonl'), open(src / 'replay-index.jsonl'), strict=True):
        r, e = json.loads(a), json.loads(b)
        if r.get('new_run'): first = True
        if r.get('reset') or r.get('new_run'): pending, fresh = [], True
        pending += r['prompt']
        if 'prompt' in e['points']:
            ri.write(json.dumps(dict(prompt=pending, output=[], reset=fresh, new_run=first)) + '\n'); ix.write(json.dumps(e) + '\n')
            pending, fresh, first, n = [], False, False, n + 1
        pending += r['output']
print(n, 'prompts')
