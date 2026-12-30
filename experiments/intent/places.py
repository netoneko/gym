"""places.py RUNS OUT: the input for sage-profile. The first turn of every run (the turn that decides), up to its last place, and an index of places.

Places: `prompt` before a word is written; `think4`, `think8`, `think16`, `think32` if the thought is longer; `closed` after </think>; `marker` after <tool_call>.
`marker` tells that a tool is called but not which. `named`: the first word at which the name of the operation is already written in the thought."""
import json, sys
from pathlib import Path
from store import NAMES

CLOSE, CALL = 248069, 248058
runs, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
with open(out / 'input.jsonl', 'w') as f, open(out / 'index.jsonl', 'w') as g:
    for p in sorted(runs.glob('*-*.json')):
        r = json.loads(p.read_text()); t = r['turns'][0]; ids = t['output_ids']; P = {'prompt': 0}
        close = ids.index(CLOSE) if CLOSE in ids else None
        for n in (4, 8, 16, 32):
            if close is not None and n < close: P[f'think{n}'] = n
        if close is not None: P['closed'] = close + 1
        if CALL in ids: P['marker'] = ids.index(CALL) + 1
        at = sorted(set(P.values()))
        f.write(json.dumps(dict(id=p.stem, prompt=t['prompt_ids'], output=ids[:max(at)], at=at)) + '\n')
        thought = t['message'].get('reasoning_content') or ''
        g.write(json.dumps(dict(id=p.stem, places=P, at=at, thought=thought, first=r['first'], **{k: r[k] for k in ('case', 'family', 'split', 'intent', 'seed', 'names', 'order')}, right=r['grade']['right'] if r['split'] == 'search' else None, prompt_words=len(t['prompt_ids']))) + '\n')
