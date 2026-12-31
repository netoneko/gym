"""rank.py DEV_ROWS: the order of the strategies from the dev matrix, by a rule fixed before it was run, written into registry.json as version 2.
For each kind of failure a strategy's score is mended parts for 1000 units of cost: (mended + 2 m) / (cost + 2 c) * 1000, where m and c are its own share and mean cost over all kinds; so a kind with few cases leans on the rest. The best score comes first. A strategy that mended nothing anywhere is left out. R0 is put last if it is not in. `fixed` is the best over all kinds among those usable at half of the failures or more."""
import json, sys, collections as C
from pathlib import Path
KINDS = ('unread input', 'input changed', 'wrong output', 'repeats', 'never written', 'missing tool')
def rank(rows, names):
    D = C.defaultdict(list); fails = set()
    for r in rows:
        if r.get('eligible'): D[r['key'][2]].append((r['kind'], r['helped'], r['cost'])); fails.add(tuple(r['key'][:2]))
    A = {n: (sum(h for _, h, _ in L) / len(L), sum(c for *_, c in L) / len(L), len(L)) for n in names if (L := D[n])}; score = lambda n, k: (sum(h for q, h, _ in D[n] if q == k) + 2 * A[n][0]) / (sum(c for q, _, c in D[n] if q == k) + 2 * A[n][1]) * 1000
    good = [n for n in A if A[n][0] > 0]; order = {k: sorted(good, key=lambda n: -score(n, k)) for k in (*KINDS, 'unknown')}
    for L in order.values():
        if 'R0' not in L: L.append('R0')
    if 'R6' in order['missing tool']: order['missing tool'].remove('R6')
    order['missing tool'].insert(0, 'R6')   # by its meaning: it says what is not installed, and no other does
    fixed = max((n for n in good if A[n][2] * 2 >= len(fails)), key=lambda n: A[n][0] / A[n][1]); return A, D, order, fixed, len(fails)
if __name__ == '__main__':
    p = Path(__file__).with_name('registry.json'); reg = json.loads(p.read_text()); A, D, order, fixed, n = rank([json.loads(l) for l in open(sys.argv[1])], reg['strategies']); print(n, 'failures', dict(C.Counter(k for k, *_ in D['R0'])))
    for x, (share, cost, m) in sorted(A.items(), key=lambda t: -t[1][0] / t[1][1]): print(f'{x}: mended {round(share * m)} of {m}, mean cost {cost:.0f}, for 1000 units {1000 * share / cost:.2f}  ' + ', '.join(f'{k} {sum(h for q, h, _ in D[x] if q == k)}/{sum(q == k for q, *_ in D[x])}' for k in KINDS if any(q == k for q, *_ in D[x])))
    print('order', json.dumps(order)); print('fixed', fixed)
    if '--write' in sys.argv: reg.update(version=2, ranked_from=f'dev matrix, {n} failures, by rank.py', ranked=order, fixed=fixed); p.write_text(json.dumps(reg, indent=1) + '\n')
