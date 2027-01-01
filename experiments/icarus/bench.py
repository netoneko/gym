"""bench.py OUT RULES JOB:SEED..: solve.py for several jobs with one loaded model. Rows are appended to OUT/rows.jsonl. A run that breaks is written down as broken and the next one gets a new model."""
import json, os, sys, traceback
from pathlib import Path
import joined, live, solve   # joined first: it says where live is
new, one = live.Socrates, []
def get(*a):
    if not one: one.append(new(*a))
    return one[0]
live.Socrates = get; out, rules = Path(sys.argv[1]), int(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
for x in sys.argv[3:]:
    job, seed = x.split(':'); d = out / f'{job}-{seed}'
    if d.exists(): continue
    try: solve.main(d, job, int(seed), rules); r = json.loads((d / 'row.json').read_text())
    except Exception as e: traceback.print_exc(); r = dict(task=job, seed=int(seed), rules=rules, end='broken', why=repr(e)[:300]); one.clear()
    with open(out / 'rows.jsonl', 'a') as f: f.write(json.dumps(r) + '\n')
