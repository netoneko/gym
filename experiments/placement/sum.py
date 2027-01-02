"""sum.py EVIDENCE/placement: finished blocks by the old grade, each arm against A."""
import json, sys
from pathlib import Path
R = [json.loads(l) for f in sorted(Path(sys.argv[1]).glob('*-[123]/rows.jsonl')) for l in open(f)]; G = {(r['model'], r['task'], r['arm']): r for r in R}
for m in ('lfm3', 'bonsai'):
    T = sorted({r['task'] for r in R if r['model'] == m})
    for a in 'ABCD' if T else '': X = [(G[m, t, 'A']['grade'], G[m, t, a]['grade']) for t in T]; print(m, a, 'right', sum(y for _, y in X), 'of', len(T), 'saved', sum(y and not x for x, y in X), 'spoiled', sum(x and not y for x, y in X), 'seconds', round(sum(G[m, t, a]['seconds'] for t in T)))
