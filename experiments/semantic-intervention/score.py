"""score.py BLIND RUNS: opens the keys. Arms, pairs, intervals, her verdicts against the first calls read by hand, her hints, time."""
import json, random, sys, itertools
from math import comb
from pathlib import Path
B, Q = Path(sys.argv[1]), Path(sys.argv[2])
def labels(f, key): K = json.loads((B / key).read_text()); return {(l.split()[0],) + tuple(K[f'{l.split()[0]}/{c}']): x for l in (B / f).read_text().split('\n') if l.strip() for c, x in zip('abcdefghij', l.split()[1], strict=False)}, {k: tuple([k.split('/')[0]] + v) for k, v in K.items()}
H, K = labels('read-by-hand.txt', 'answers-key.json'); P, _ = labels('first-read.txt', 'first-key.json'); assert len(H) == len(K) == 202 and len(P) == 120, (len(H), len(K), len(P))
edge = {K[k] for k in (B / 'borderline.txt').read_text().split()}; rows = [json.loads(l) for d in sorted(Q.glob('*-[123]')) for l in open(d / 'rows.jsonl')]; assert len(rows) == 600
G = {(r['model'], r['task'], r['arm']): r for r in rows}; ok = lambda r, flip=False: (H[r['task'], r['model'], r['run']] == '1') != (flip and (r['task'], r['model'], r['run']) in edge)
def p(a, b): n = a + b; return 1.0 if not n else min(1, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)
tasks = sorted({r['task'] for r in rows}); rng = random.Random(5)
for m in (('lfm3',), ('bonsai',), ('lfm3', 'bonsai')):
    print('\n' + ' + '.join(m))
    for a in 'ABCDE':
        X = [(ok(G[n, t, 'A']), ok(G[n, t, a]), G[n, t, a]) for n in m for t in tasks]; s = sum(not x and y for x, y, _ in X); q = sum(x and not y for x, y, _ in X); sec = sum(r['worker'] + r['review'] for *_, r in X); R = sum(y for _, y, _ in X)
        D = {t: sum(ok(G[n, t, a]) - ok(G[n, t, 'A']) for n in m) for t in tasks}; z = sorted(sum(D[t] for t in rng.choices(tasks, k=60)) for _ in range(4000)); print(a, 'right', R, 'of', len(X), 'saved', s, 'spoiled', q, 'p %.2f' % p(s, q), 'interval', z[100], z[3899], 'old', sum(r['grade'] for *_, r in X), 'borderline turned', sum(ok(G[n, t, a], True) for n in m for t in tasks), 's', round(sec), 's/right %.0f' % (sec / R), 'GLM s', round(sum(r['review'] for *_, r in X)), 'tokens', sum(r['glm_read'] + r['glm_wrote'] for *_, r in X))
    C = {}
    for n in m:
        for t in tasks: k = (P[t, n, 'A'], G[n, t, 'B']['first']); C[k] = C.get(k, 0) + 1
    print('first call by hand x hers', {f'{a}/{b}': c for (a, b), c in sorted(C.items(), key=str)})
    for x in '01?x': Y = [ok(G[n, t, 'A']) for n in m for t in tasks if P[t, n, 'A'] == x]; print('  first call', x, 'then right', sum(Y), 'of', len(Y))
    S = [(n, t) for n in m for t in tasks if G[n, t, 'B']['stepped_in_first']]; print('stepped in', len(S), {a: sum(ok(G[n, t, a]) for n, t in S) for a in 'ABCDE'})
    L = {}
    for n in m:
        for t in tasks: k = (str(G[n, t, 'C']['last']), 'right' if ok(G[n, t, 'A']) else 'wrong'); L[k] = L.get(k, 0) + 1
    print('her end verdict x baseline', L); W = [(ok(G[n, t, 'A']), ok(G[n, t, 'C'])) for n in m for t in tasks if G[n, t, 'C']['stepped_in_last']]; W2 = [(ok(G[n, t, 'B']), ok(G[n, t, 'D'])) for n in m for t in tasks if G[n, t, 'D']['stepped_in_last'] and G[n, t, 'B']['stepped_in_first']]; print('corrections after A (before, after)', {k: W.count(k) for k in set(W)}, 'after B', {k: W2.count(k) for k in set(W2)})
print('\ncases'); 
for n in ('lfm3', 'bonsai'):
    for t in tasks:
        v = {a: int(ok(G[n, t, a])) for a in 'ABCDE'}
        if len(set(v.values())) > 1 or G[n, t, 'B']['stepped_in_first']: print(n, t, v, 'call', P[t, n, 'A'], 'in' if G[n, t, 'B']['stepped_in_first'] else '', G[n, t, 'C']['last'], G[n, t, 'D']['last'])
print('\nold grade and hand differ'); print([(n, t, r, 'hand ' + H[t, n, r]) for (n, t, r) in sorted({(r['model'], r['task'], r['run']) for r in rows if r['grade'] != ok(r)})])
