"""rules.py RUNS..: where the rules of solve.py would have stopped a recorded run of Meow. Nothing is asked of the model."""
import json, sys, tempfile
from pathlib import Path
import joined, solve
from receipts import Journal
for r in map(Path, sys.argv[1:]):
    task = r.name.split('-')[1]; F = joined.H.parent / f'errands/collect/{task}.files'; n = sum(1 for _ in open(r / 'requests.jsonl'))
    with tempfile.TemporaryDirectory() as t:
        J = joined.Joined(None, t, Journal(Path(t) / 'j')); S, _ = joined.recorded(J, r, F if F.exists() else None, n - 1); print(r.name, [(s.name, f[0], 'back to', f[1].name, 'before the approach', solve.clean(s, f[1]).name) for s in S for f in [solve.failure(J.given, s)] if f] or 'never', flush=True)
