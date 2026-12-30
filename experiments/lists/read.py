"""read.py OUT: does a list help? The measures were written before the main runs (docs/plan-lists.md).

Main: share of parts right, `given` minus `free`, jobs of 7 and 20 parts, mean over the seeds of a job first. 95% by drawing jobs again, p by flipping the sign of jobs.
Everything else is second: the other pairs, whole jobs right, one-part and three-part jobs, turns, seconds, stopping early, what the list says against what is true."""
import json, random, sys
from collections import defaultdict
from itertools import product
from pathlib import Path
from arms import ARMS
R = [json.loads(p.read_text()) for p in sorted(Path(sys.argv[1]).glob('*.json'))]; R = [r for r in R if r.get('complete')]; rng = random.Random(5)
words = lambda r: sum(len(t['output_ids']) for t in r['turns'])
def by_job(Q, arm, f): D = defaultdict(list); [D[r['case']].append(f(r)) for r in Q if r['arm'] == arm]; return {k: sum(v) / len(v) for k, v in D.items()}
def pair(Q, a, b, f):
    A, B = by_job(Q, a, f), by_job(Q, b, f); d = [A[k] - B[k] for k in sorted(A.keys() & B.keys())]
    if not d: return 'none'
    m = sum(d) / len(d); X = sorted(sum(rng.choices(d, k=len(d))) / len(d) for _ in range(10000)); flips = list(product((1, -1), repeat=len(d))) if len(d) <= 15 else [[rng.choice((1, -1)) for _ in d] for _ in range(20000)]
    p = sum(abs(sum(s * x for s, x in zip(F, d))) >= abs(sum(d)) - 1e-9 for F in flips) / len(flips); return f'{m:+.3f} [{X[250]:+.3f}, {X[9749]:+.3f}] p={p:.3f} jobs better {sum(x > 1e-9 for x in d)} worse {sum(x < -1e-9 for x in d)} of {len(d)}'
G = {'long and mid': ('mid', 'long'), 'long': ('long',), 'mid': ('mid',), 'short': ('short',), 'one': ('one',), 'pilot': ('pilot',)}; share = lambda r: r['grade']['share']; whole = lambda r: r['grade']['success']
for g, S in G.items():
    Q = [r for r in R if r['group'] in S]
    if not Q: continue
    print(f'\n== {g}'); 
    for a in ARMS:
        A = [r for r in Q if r['arm'] == a]; n = len(A)
        if not n: continue
        early = [r for r in A if r['stop'] == 'assistant' and not whole(r)]; stops = defaultdict(int); [stops.__setitem__(r['stop'], stops[r['stop']] + 1) for r in A]
        print(f"  {a:6} runs {n:3}  parts {sum(map(share, A)) / n:.3f}  whole {sum(map(whole, A)):3}  turns {sum(len(r['turns']) for r in A) / n:5.1f}  words {sum(map(words, A)) / n:6.0f}  s {sum(r['seconds'] for r in A) / n:4.0f}  answered with parts missing {len(early):3}  stops {dict(stops)}")
    for a, b in (('given', 'free'), ('given', 'bash'), ('given', 'text'), ('text', 'bash'), ('free', 'bash')): print(f'  {a} - {b}: parts {pair(Q, a, b, share)}'); print(f"  {'':{len(a + b) + 3}}  whole {pair(Q, a, b, whole)}")
    A = [r for r in Q if r['arm'] == 'free']; made = [r for r in A if any(e['name'] == 'task_add' and not e['status'] for t in r['turns'] for e in t['events'])]; print(f'  free: a list made in {len(made)} of {len(A)}')
    C = defaultdict(int)
    for r in Q:
        if r['arm'] != 'given': continue
        last = next((e['items'] for t in reversed(r['turns']) for e in reversed(t['events'])), r['there'])
        for t, ok in zip(last, r['grade']['parts']): C[t['status'], 'right' if ok else 'wrong'] += 1
    print('  given: last state of the task against the truth', dict(C))
    K = defaultdict(lambda: [0, 0])
    import jobs; J = {j['id']: j for w in ('pilot', 'main') for j in jobs.build(w)}
    for r in Q:
        for p, ok in zip(J[r['case']]['parts'], r['grade']['parts']): K[p['kind']][ok] += 1
    print('  hardest parts:', ', '.join(f'{k} {v[1]}/{sum(v)}' for k, v in sorted(K.items(), key=lambda x: x[1][1] / sum(x[1]))[:7]))
