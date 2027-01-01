"""bench.py OUT SEED TASK..: tb.py for several tasks with one loaded model. A run that breaks is written down as broken; the next one gets a new model."""
import json, sys, traceback
from pathlib import Path
import tb
new, one = tb.live.Socrates, []
def get(*a):
    if not one: one.append(new(*a))
    return one[0]
tb.live.Socrates = get; out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for t in sys.argv[3:]:
    if (out / t).exists(): continue
    try: r = tb.main(out / t, t, int(sys.argv[2]))
    except Exception as e: traceback.print_exc(); r = dict(task=t, end='broken', why=repr(e)[:300]); one.clear()
    with open(out / 'rows.jsonl', 'a') as f: f.write(json.dumps(r) + '\n')
