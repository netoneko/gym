"""fuse_read.py RUNS [STEPS.jsonl]: what was fixed before the main runs in docs/plan-fuse.md, and then the description.
1  steps: seconds from a silent write to the next one, `shown` minus `bare` at the same place, places averaged in a job. Main.
2  whole runs: log of the seconds, fusion - stock; seeds averaged in a job; chains and mixed apart. 3  parts right, the same.
95% by drawing jobs again, p by flipping the sign of jobs."""
import json, math, random, sys
from collections import Counter, defaultdict
from pathlib import Path
from scan import CAT, found, load
ARMS = ('stock', 'prompt', 'fusion', 'quiet'); rng = random.Random(7); mean = lambda v: sum(v) / len(v)
def test(d):
    if len(d) < 2: return None
    X = sorted(mean(rng.choices(d, k=len(d))) for _ in range(10000)); m = mean(d); p = mean([abs(mean([x * rng.choice((1, -1)) for x in d])) >= abs(m) - 1e-12 for _ in range(10000)]); return m, X[250], X[9749], p, sum(x < -1e-9 for x in d), sum(x > 1e-9 for x in d), len(d)
pct = lambda r: 'none' if not r else f'{math.exp(r[0]) - 1:+.1%} [{math.exp(r[1]) - 1:+.1%}, {math.exp(r[2]) - 1:+.1%}] p={r[3]:.3f} jobs faster {r[4]} slower {r[5]} of {r[6]}'
pts = lambda r: 'none' if not r else f'{100 * r[0]:+.1f} [{100 * r[1]:+.1f}, {100 * r[2]:+.1f}] p={r[3]:.3f} jobs worse {r[4]} better {r[5]} of {r[6]}'
def jobs(Q, f): D = defaultdict(list); [D[r['case']].append(f(r)) for r in Q]; return {k: mean(v) for k, v in D.items()}
def pair(Q, a, b, f): A, B = jobs([r for r in Q if r['arm'] == a], f), jobs([r for r in Q if r['arm'] == b], f); return test([A[k] - B[k] for k in sorted(A.keys() & B.keys())])
def reads(r):
    """(turns of nothing but cat, those of a file that the command before wrote, by its receipt or its text)"""
    n = m = 0
    for a, t in zip([None] + r['turns'], r['turns']):
        c = CAT.fullmatch(str(t['events'][0]['args'].get('command', ''))) if len(t['events']) == 1 else None
        if c: n += 1; m += bool(a and any(c[2] in str(e['args'].get('command', '')) and '>' in str(e['args'].get('command', '')) for e in a['events']))
    return n, m
def steps(f):
    R = [json.loads(l) for l in open(f)]; print(f'\n== the same place, with and without the file: {len(R)} places')
    for g in ('chain', 'mix', 'pilot'):
      Q = [r for r in R if r['group'] == g]
      side = lambda r, h: next(x for x in r['both'] if x['how'] == h); right = lambda r, x: sum(x['hold']) - sum(r['hold'])
      for one in ('shown', 'quiet') if Q else ():
        D = defaultdict(list); L = defaultdict(list); H = defaultdict(list)
        for r in Q: s, b = side(r, one), side(r, 'bare'); D[r['case']].append(s['seconds'] - b['seconds']); H[r['case']].append(right(r, s) - right(r, b)); L[r['case']].append((s['seconds'], b['seconds']))
        t = test([mean(v) for v in D.values()]); h = test([mean(v) for v in H.values()]); S, B = [sum(x[i] for v in L.values() for x in v) for i in (0, 1)]
        print(f"  {g}: {len(Q)} places, {len(D)} jobs. {one} - bare " + (f'{t[0]:+.2f} s [{t[1]:+.2f}, {t[2]:+.2f}] p={t[3]:.4f} jobs faster {t[4]} slower {t[5]}' if t else 'too few jobs') + f'; all seconds {S:.0f} against {B:.0f} = {S / B - 1:+.1%}'); print(f'    parts gained in the step: ' + pts(h) + ' (hundredths of a part)')
      for h in ('bare', 'shown', 'quiet') if Q else (): X = [side(r, h) for r in Q]; first = [CAT.fullmatch(str(e['args'].get('command', ''))) and True or False for x in X for e in x['turns'][0]['events'][:1]]; print(f"    {h:5} s {mean([x['seconds'] for x in X]):.2f}  turns {mean([len(x['turns']) for x in X]):.2f}  words {mean([sum(t['words'] for t in x['turns']) for x in X]):.0f}  begins with cat {sum(first)}  ends {dict(Counter(x['end'] for x in X))}")
if __name__ == '__main__':
    R = [r for r in load(sys.argv[1]) if r.get('complete')]; lg = lambda r: math.log(r['seconds']); share = lambda r: r['grade']['share']
    if len(sys.argv) > 2: steps(sys.argv[2])
    for g in ('chain', 'mix', 'pilot'):
        Q = [r for r in R if r['group'] == g]
        if not Q: continue
        print(f'\n== {g}, whole runs')
        for a in ARMS:
            A = [r for r in Q if r['arm'] == a]; T = [t for r in A for t in r['turns']]; E = [e for t in T for e in t['events']]; n = len(A); c = [reads(r) for r in A]
            if n: print(f"  {a:6} runs {n:3}  s {mean([r['seconds'] for r in A]):5.0f}  parts {mean([share(r) for r in A]):.3f}  whole {sum(r['grade']['success'] for r in A):3}  turns {len(T) / n:5.1f}  calls {len(E) / n:5.1f}  words {sum(len(t['output_ids']) for t in T) / n:6.0f}  read {sum(t['read_words'] for t in T) / n:6.0f} in {sum(t['read_ms'] for t in T) / n / 1000:4.1f} s  cats {sum(x[0] for x in c) / n:.1f}, just written {sum(x[1] for x in c) / n:.1f}  observed {sum(len(e['observed']) for e in E) / n:.0f} bytes in {1000 * sum(e['watched'] for e in E) / n:.1f} ms  silent write then cat {100 * sum(t['seconds'] for r in A for t in found(r)) / sum(r['seconds'] for r in A):.1f}% of time  stops {dict(Counter(r['stop'] for r in A))}")
        for a, b in (('fusion', 'stock'), ('prompt', 'stock'), ('fusion', 'prompt'), ('quiet', 'stock'), ('fusion', 'quiet')): print(f'  {a} / {b}: time {pct(pair(Q, a, b, lg))}\n      parts {pts(pair(Q, a, b, share))}')
