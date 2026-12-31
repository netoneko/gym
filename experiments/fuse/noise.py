"""noise.py RUNS: how well can run times of two arms be told apart? From the old `look` runs, whose arms differ in one sentence. For planning only."""
import math, random, sys
from collections import defaultdict
from scan import load
R = [r for r in load(sys.argv[1]) if r['group'] == 'chain']; D = defaultdict(list)
for r in R: D[r['case'], r['arm']].append(r['seconds'])
J = sorted({c for c, _ in D}); mean = lambda v: sum(v) / len(v); sd = lambda v: (sum((x - mean(v)) ** 2 for x in v) / (len(v) - 1)) ** .5
within = mean([sd([math.log(x) for x in v]) ** 2 for v in D.values()]) ** .5; print(f'spread of one run around its job and arm, log scale: {within:.2f}')
for a, b in (('care', 'plain'), ('look', 'plain'), ('expect', 'plain'), ('expect', 'look')):
    d = [mean([math.log(x) for x in D[j, a]]) - mean([math.log(x) for x in D[j, b]]) for j in J]; print(f'  {a} / {b}: {math.exp(mean(d)) - 1:+.1%}, spread over jobs {sd(d):.2f}')
for jobs in (16, 32, 64):
    for seeds in (3, 6): print(f'  {jobs} jobs x {seeds} seeds: 95% half-width if only the seeds spread, {1.96 * within * (2 / seeds / jobs) ** .5:.1%}')
