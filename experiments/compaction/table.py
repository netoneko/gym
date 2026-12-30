"""table.py s-*.jsonl: what survived, by arm, depth and kind."""
import json, statistics as st, sys
from collections import Counter, defaultdict
R = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
Q = [r for r in R if r['kind'] != 'compaction']; C = [r for r in R if r['kind'] == 'compaction']
arms = ('own', 'form', 'plain', 'forget'); n = len({r['seed'] for r in R})
print(n, 'stories. Right / made up or wrong / outdated / says unknown, of', n * 8)
for a in arms:
    for d in (0, 1, 2, 4, 8):
        c = Counter(r['grade'] for r in Q if r['arm'] == a and r['depth'] == d)
        if c: print(f'{a:7}{d}  {c["right"]:3} {c["wrong"]:3} {c["stale"]:3} {c["unknown"]:3}')
print('\nright per kind, depth 1 2 4 8')
for a in arms[:3]:
    print(a, {k: ' '.join(str(sum(r['grade'] == 'right' for r in Q if (r['arm'], r['kind'], r['depth']) == (a, k, d))) for d in (1, 2, 4, 8)) for k in dict.fromkeys(r['kind'] for r in Q)})
print('\nper story at depth 8:', {a: [sum(r['grade'] == 'right' for r in Q if (r['arm'], r['depth'], r['seed']) == (a, 8, s)) for s in sorted({r['seed'] for r in R})] for a in arms})
for a in arms[:3]:
    c = [r for r in C if r['arm'] == a]
    print(a, 'broken', sum(bool(r['broken']) for r in c), 'of', len(c), 'asked again', sum(r['tries'] > 1 for r in c), 'median seconds', st.median([r.get('seconds') or 0 for r in c]), 'median characters at', {d: st.median(len(r['text']) for r in c if r['depth'] == d) for d in (1, 2, 4, 8)})
