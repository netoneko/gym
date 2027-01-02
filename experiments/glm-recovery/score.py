"""score.py BLIND TRIES EVIDENCE/rules READINGS: opens the key. Right by hand, P and G, by case; the recorded run's own label; what she said of it."""
import json, sys, random
from collections import Counter, defaultdict
from math import comb
from pathlib import Path
B, tries, E, Q = map(Path, sys.argv[1:5]); K = json.loads((B / 'key.json').read_text()); H = {tuple(K[f'{t}/{c}'][:2]) + (t, K[f'{t}/{c}'][2]): x == '1' for t, v in (l.split() for l in (B / 'read-by-hand.txt').read_text().split('\n') if l) for c, x in zip('abcdefghijklmnop', v)}; edge = {tuple(K[x][:2]) + (x.split('/')[0], K[x][2]) for x in (B / 'borderline.txt').read_text().split()}
K2 = json.loads((E / 'key.json').read_text()); was = {(*K2[f'{t}/{s}'][:2], t): x == '1' for t, v in (l.split()[:2] for l in (E / 'read-by-hand.txt').read_text().split('\n') if l.strip()) for s, x in zip('abcd', v)}
R = [json.loads(l) for l in open(tries)]; G = {(r['model'], r['arm'], r['task'], r['seed']): r for r in R}; C = defaultdict(lambda: dict(P={}, G={}))
for k, x in H.items(): C[k[0], k[2]][k[1]][k[3]] = x
p = lambda a, b: min(1, 2 * sum(comb(a + b, i) for i in range(min(a, b) + 1)) / 2 ** (a + b)) if a + b else 1
for good in (False, True):
    print('\nrecorded run', 'right' if good else 'wrong')
    for m in ('lfm3', 'bonsai', None):
        X = [(k, v) for k, v in C.items() if was[k[0], 'plain', k[1]] == good and m in (k[0], None)]
        if not X: continue
        s = {a: [sum(sum(v[a].values()) for _, v in X), sum(len(v[a]) for _, v in X)] for a in 'PG'}; w = Counter(('G' if sum(v['G'].values()) / len(v['G']) > sum(v['P'].values()) / len(v['P']) else 'P' if sum(v['G'].values()) / len(v['G']) < sum(v['P'].values()) / len(v['P']) else 'same') for _, v in X); print(m or 'both', 'cases', len(X), s, 'better', dict(w), 'p %.2f' % p(w['G'], w['P']), 'never', sum(not any(v['P'].values()) and not any(v['G'].values()) for _, v in X), 'any P', sum(any(v['P'].values()) for _, v in X), 'any G', sum(any(v['G'].values()) for _, v in X))
        e = {a: [sum((not x) if (k[0], a, k[1], sd) in edge else x for k, v in X for sd, x in v[a].items())] for a in 'PG'}; print('   borderline turned', e, 'seconds', {a: round(sum(G[k[0], a, k[1], sd]['seconds'] for k, v in X for sd in v[a])) for a in 'PG'})
print('\nby case')
for k, v in sorted(C.items()):
    f = json.loads((Q / f'{k[0]}-{k[1]}' / 'finding.json').read_text()) if (Q / f'{k[0]}-{k[1]}' / 'finding.json').exists() else {}; f = f.get('finding') or f; print(*k, 'run', 'right' if was[k[0], 'plain', k[1]] else 'wrong', 'P', [int(x) for x in v['P'].values()], 'G', [int(x) for x in v['G'].values()], 'turn', f.get('turn'), '|', (f.get('rule') or f.get('note') or '')[:330])
print('\nhand and old grade differ', [(k, 'hand', int(x), 'old', int(bool(G[k[0], k[1], k[2], k[3]]['grade']))) for k, x in sorted(H.items()) if x != bool(G[k[0], k[1], k[2], k[3]]['grade'])])
