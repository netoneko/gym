"""look_read.py OUT: does looking at each result help? Written before the main runs (docs/plan-look.md). Main: share of parts right, `expect` minus `care`, all jobs."""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path[:0] = ['../lists', '../task-management', '../atlas']
import look_jobs; from look import ARMS
sys.argv = [sys.argv[0], sys.argv[1]]; R = [json.loads(p.read_text()) for p in sorted(Path(sys.argv[1]).glob('*.json'))]; R = [r for r in R if r.get('complete')]
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()): sys.argv[1] = '/nonexistent'; from read import pair   # its own report is over no runs
J = {j['id']: j for w in ('pilot', 'main') for j in look_jobs.build(w)}; share = lambda r: r['grade']['share']; whole = lambda r: r['grade']['success']
def trace(r):
    """For a chain: parts printed after they were made, wrong at the first writing, and of those mended by the end."""
    E = [e for t in r['turns'] for e in t['events'] if e['name'] == 'bash' and e['hold']]; seen = wrong = mended = 0
    for i, p in enumerate(J[r['case']]['parts']):
        f = re.escape(p['out']); C = [str(e['args'].get('command', '')) for e in E]; w = next((k for k, c in enumerate(C) if re.search(rf'(>\s*|tee\s+|-o\s+|\bmv\b[^;&|\n]*\s)[\"\']?(/testbed/)?{f}\b', c)), None)
        if w is None: continue
        seen += any(re.search(rf'\b(cat|head|tail|nl|od|less|paste|diff)\b[^|;&>\n]*\b{f}(?![^;&|\n]*[>|])', c) for c in C[w:])
        if not E[w]['hold'][i]: wrong += 1; mended += r['grade']['parts'][i]
    return seen, wrong, mended
for g, S in {'all': ('chain', 'mix'), 'chain': ('chain',), 'mix': ('mix',), 'pilot': ('pilot',)}.items():
    Q = [r for r in R if r['group'] in S]
    if not Q: continue
    print(f'\n== {g}')
    for a in ARMS:
        A = [r for r in Q if r['arm'] == a]; n = len(A)
        if not n: continue
        print(f"  {a:6} runs {n:3}  parts {sum(map(share, A)) / n:.3f}  whole {sum(map(whole, A)):3}  turns {sum(len(r['turns']) for r in A) / n:5.1f}  words {sum(len(t['output_ids']) for r in A for t in r['turns']) / n:6.0f}  s {sum(r['seconds'] for r in A) / n:4.0f}  stops {dict(Counter(r['stop'] for r in A))}")
        T = [trace(r) for r in A if 'out' in J[r['case']]['parts'][0]]
        if T: print(f"  {'':6} chains: printed after writing {sum(t[0] for t in T)} of {8 * len(T)}, wrong at first {sum(t[1] for t in T)}, mended {sum(t[2] for t in T)}")
    for a, b in (('expect', 'care'), ('expect', 'look'), ('expect', 'plain'), ('look', 'care'), ('care', 'plain')): print(f'  {a} - {b}: parts {pair(Q, a, b, share)}\n      whole {pair(Q, a, b, whole)}')
    K = defaultdict(lambda: [0, 0]); [K[p['kind']].__setitem__(ok, K[p['kind']][ok] + 1) for r in Q for p, ok in zip(J[r['case']]['parts'], r['grade']['parts'])]
    print('  hardest parts:', ', '.join(f'{k} {v[1]}/{sum(v)}' for k, v in sorted(K.items(), key=lambda x: x[1][1] / sum(x[1]))[:7]))
