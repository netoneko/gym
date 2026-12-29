"""steer_scores.py FILE...: what each direction did, over all tasks."""
import json
import sys

import numpy as np

for path in sys.argv[1:]:
    rows = [json.loads(l) for l in open(path)]
    end = lambda t: t.get('after', t)  # behind the thinking when it was generated
    zero = np.array([end(r['trials'][0])['margin'] for r in rows])
    y = np.array([r['label'] for r in rows])
    print(f"{path.split('/')[-1]}: {len(rows)} tasks, direction {np.mean([r['norm'] for r in rows]):.2f} long, states {np.mean([r['state'] for r in rows]):.1f}; calls untouched {int((zero > 0).sum())}, "
          f"agree with the transcript {int(((zero > 0) == y).sum())}")
    for j, t in enumerate(rows[0]['trials'][1:], 1):
        m = np.array([end(r['trials'][j])['margin'] for r in rows]); d = m - zero
        se = d.std(ddof=1)/len(d)**.5
        print(f"  {t['direction']:9}{t['dose']:+6.2f}  margin {d.mean():+6.2f} +- {1.96*se:4.2f}  up on {int((d > 0).sum()):2}  calls {int((m > 0).sum()):2}  stop->call {int(((zero <= 0) & (m > 0)).sum()):2}  call->stop {int(((zero > 0) & (m <= 0)).sum()):2}")
