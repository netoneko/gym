"""score.py RUN BLIND: joins the labels read by hand with the key. Right counts are of cases; an arm's run may be shared with another arm."""
import json, random, sys
from collections import Counter
from math import comb
from pathlib import Path
O, B = map(Path, sys.argv[1:3]); J = lambda f: json.loads((B / f).read_text()); L = lambda f: [json.loads(l) for l in open(O / f)]
def labels(f, key, mark):
    K = J(key); G = {}
    for l in (B / f).read_text().split('\n'):
        if l.strip():
            n, v = l.split(); have = [k for k in K if k.startswith(n + '/')]; assert len(have) == len(v), (n, len(have), len(v))
            for i, x in enumerate(v): G[f'{n}/{mark(i)}'] = int(x)
    assert set(G) == set(K), set(K) ^ set(G); return G, K
G, K = labels('runs-by-hand.txt', 'runs-key.json', lambda i: 'abcdefghijklmnop'[i]); R, RK = labels('readings-by-hand.txt', 'readings-key.json', lambda i: str(i + 1))
edge = {(K[k][0], k.split('/')[0], K[k][1]) for k in (B / 'runs-borderline.txt').read_text().split()}; ok = {(K[k][0], k.split('/')[0], K[k][1]): v for k, v in G.items()}; good = {(k.split('/')[0], RK[k]['text']): v for k, v in R.items()}
rows = L('rows.jsonl'); X = {(r['model'], r['task'], r['way']): r for r in L('runs.jsonl')}; A = {(r['model'], r['task'], r['arm']): r for r in rows}; cases = sorted({(m, t) for m, t, _ in A})
p = lambda a, b: 1.0 if a + b == 0 else min(1, 2 * sum(comb(a + b, i) for i in range(min(a, b) + 1)) / 2 ** (a + b)); hit = lambda c, a: ok[(*c, A[(*c, a)]['run'])]
for a in 'NBCEDF':
    z = [(*c, A[(*c, a)]['run']) for c in cases]; better, worse = [sum((hit(c, a) - hit(c, 'N')) == s for c in cases) for s in (1, -1)]
    print(a, 'right', sum(ok[k] for k in z), 'lfm3', sum(ok[k] for k in z if k[0] == 'lfm3'), 'of 17 bonsai', sum(ok[k] for k in z if k[0] == 'bonsai'), 'of 16; against N better', better, 'worse', worse, 'p %.2f' % p(better, worse), '; borderline turned', sum((1 - ok[k]) if k in edge else ok[k] for k in z), '; old grade', sum(bool(X[k]['grade']) for k in z), '; worker s', round(sum(X[k]['seconds'] for k in z)), 'deadlines', sum(X[k]['end'] == 'deadline' for k in z))
print('own against other, first round C/E:', [sum((hit(c, 'C') - hit(c, 'E')) == s for c in cases) for s in (1, -1)], 'second D/F:', [sum((hit(c, 'D') - hit(c, 'F')) == s for c in cases) for s in (1, -1)])
V = {}; final = Counter()
for f in sorted((O / 'readings').glob('*/*.json')):
    r = json.loads(f.read_text()); V.setdefault((r['worker'], r['task']), {})[f.stem] = r
print(sorted({k for v in V.values() for k in v}))
for w in ('lfm3', 'bonsai'):
    F = [v['first'] for (m, _), v in V.items() if m == w and 'first' in v] or [next(r for r in v.values() if r['what'] == 'first') for (m, _), v in V.items() if m == w]; print(w, 'first readings right', sum(good.get((r['task'], r['reading']), 0) for r in F), 'of', len(F))
T = Counter()
for (w, t), v in V.items():
    for s, r in v.items():
        if r['what'].startswith('judge') and 'verdict' in r: T[r['what'], r['by'] == w, r['by'], r.get('verdict')] += 1
print(dict(T)); print(json.dumps({k: str(v)[:160] for k, v in next(r for v in V.values() for r in v.values() if r['what'].startswith('judge')).items()}))
T = Counter()
for c in cases:
    for a in 'BCEDF': T[c[0], a in 'DF', {1: 'right reading', 0: 'wrong reading', None: 'none'}[good.get((c[1], A[(*c, a)]['reading']))], hit(c, a)] += 1
print('run by reading given, arms B C E / D F:', *sorted(T.items()), sep='\n  ')
S_ = {}
for c in cases:
    for a in 'BCEDF': S_[(*c, A[(*c, a)]['run'])] = (good.get((c[1], A[(*c, a)]['reading'])), hit(c, a))
for m in ('lfm3', 'bonsai'):
    for g in (1, 0, None): z = [h for k, (q, h) in S_.items() if k[0] == m and q == g]; print('physical runs', m, 'reading', g, 'right', sum(z), 'of', len(z))
W = Counter()
for (w, t), v in V.items():
    for r in v.values():
        if r['what'].startswith('judge1') and r.get('verdict') in ('accept', 'reject'): W[r['by'], 'judging', w, 'right reading' if good.get((t, v['first']['reading'])) else 'wrong reading', r['verdict']] += 1
print('judges, first round:', *sorted(W.items()), sep='\n  ')
for a in 'BCEDF': z = [good.get((c[1], A[(*c, a)]['reading'])) for c in cases]; print(a, 'readings handed on: right', z.count(1), 'wrong', z.count(0), 'none', z.count(None), '; lfm3 right', sum(g == 1 for g, c in zip(z, cases) if c[0] == 'lfm3'), 'bonsai', sum(g == 1 for g, c in zip(z, cases) if c[0] == 'bonsai'))
print('changed in D from C and F from E:', sum(A[(*c, 'D')]['run'] != A[(*c, 'C')]['run'] for c in cases), sum(A[(*c, 'F')]['run'] != A[(*c, 'E')]['run'] for c in cases))
print('case by case, N B C E D F, first reading right:'); [print(' ', *c, ''.join(str(hit(c, a)) for a in 'NBCEDF'), good.get((c[1], V[c]['first']['reading']))) for c in cases]
H = Counter(hit(c, 'N') for c in cases); print('N', H, 'right in any arm', sum(any(hit(c, a) for a in 'NBCEDF') for c in cases)); secs = Counter(); [secs.update({r['what']: r['seconds']}) for v in V.values() for r in v.values()]; print({k: round(x) for k, x in secs.items()})
