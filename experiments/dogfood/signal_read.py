"""signal_read.py TRACE_DIR..: does what the layers hold tell a right try from a wrong one of the same place? Plan: docs/plan-trace.md. Needs numpy.
Two moments before the command that ends a try: the close of its last thought, and the begin of its last call. Score: within a place, how often a right try is above a wrong one; places are averaged by job, jobs once more."""
import json, sys
from pathlib import Path
import numpy as np
CLOSE, CALL = 248069, 248058; LAYERS = (2, 8, 14, 20, 26); CHEAP = ('entropy so far', 'smallest distance so far', 'log odds so far', 'tokens', 'looks')
def load(dirs):
    R = []
    for d in map(Path, dirs):
        for f in sorted(d.glob('*.index')):
            lines = [json.loads(x) for x in f.read_text().splitlines()]; raw = np.memmap(f.with_suffix('.f32'), '<f4', 'r').reshape(-1, len(LAYERS), 4096); rows = [json.loads(x) for x in f.with_suffix('.rows').read_text().splitlines()]
            for a, r in zip(lines[1:], rows):
                assert a['id'] == r['id'] and not a['budget_spent']; out = r['output']; base = a['offset'] // (4 * 4096 * len(LAYERS)); at = {p: base + i for i, p in enumerate(a['at'])}; k = {p: i for i, p in enumerate(a['read'])}; T = {}
                calls = [i for i, w in enumerate(out) if i and w == CALL]; call = calls[-1] if calls else None; close = max((i for i, w in enumerate(out) if i and w == CLOSE and (call is None or i < call)), default=None)
                if a['id']['end'] in ('wrote', 'only looked'):
                    for name, p in (('close', close), ('call', call)):
                        if p is None or p + 1 not in at: continue
                        n = k[p + 1]; own = [j for j in range(n) if not any(x <= a['read'][j] < y for x, y in r['together'])]   # moments at which Bonsai chose the next token
                        T[name] = (np.array(raw[at[p + 1]]), [np.mean([a['entropy'][j] for j in own]), min(a['margin'][j] for j in own), np.mean([a['chosen'][j] for j in own]), p, len(r['together'])])
                R.append(dict(job=a['id']['case'], place=(a['id']['case'], a['id']['turn'], a['id']['at']), right=bool(a['id']['right']), **T))
    return R
def center(X, G):
    X = X.copy()
    for g in set(G): m = G == g; X[m] -= X[m].mean(0)
    return X
def ridge(X, y, Z):
    """Trained on X, y (both without the place's mean), scores for Z. Strength 1 on scaled features, divided by their number."""
    s = X.std(0) + 1e-9; X, Z = X / s / X.shape[1] ** .5, Z / s / X.shape[1] ** .5; return Z @ X.T @ np.linalg.solve(X @ X.T + np.eye(len(X)), y)
def within(score, y, G, J):
    by = {}
    for g in set(G):
        m = G == g; a, b = score[m & y], score[m & ~y]
        by.setdefault(J[m][0], []).append(((a[:, None] > b).mean() + .5 * (a[:, None] == b).mean(), len(a) * len(b)))
    return {j: np.average([v for v, _ in L], weights=[w for _, w in L]) for j, L in by.items()}
def held_out(X, y, G, J):
    Xc, yc, s = center(X, G), center(y.astype(float)[:, None], G)[:, 0], np.zeros(len(y))
    for j in set(J): t = J != j; s[~t] = ridge(Xc[t], yc[t], Xc[~t])
    return s
def main(dirs):
    R = load(dirs); rng = np.random.default_rng(0); print(len(R), 'tries')
    for name in ('close', 'call'):
        L = [r for r in R if name in r]; n = {}
        for r in L: n.setdefault(r['place'], set()).add(r['right'])
        L = [r for r in L if len(n[r['place']]) == 2]; ids = {p: i for i, p in enumerate(sorted({r['place'] for r in L}))}; G = np.array([ids[r['place']] for r in L]); y = np.array([r['right'] for r in L]); J = np.array([r['job'] for r in L]); jobs = sorted(set(J))
        print(f'\nat the {name}: {len(L)} tries, {y.sum()} right, {len(ids)} places with both, {len(jobs)} jobs'); C = np.array([r[name][1] for r in L], float); H = np.array([r[name][0] for r in L], float); F = {'the five cheap signs': C, **{f'layer {l}': H[:, i] for i, l in enumerate(LAYERS)}, **{f'layer {l} and cheap': None for l in ()}}
        def show(what, v): v = np.array([v[j] for j in jobs]); B = np.sort(rng.choice(v, (10000, len(v))).mean(1)); print(f'{what:26s} {v.mean():.2f} [{B[250]:.2f}, {B[9749]:.2f}]  ' + ' '.join(f'{x:.2f}' for x in v))
        print(' ' * 26, 'mean, interval      ', ' '.join(j[6:8].strip('-') .rjust(4) for j in jobs))
        for i, c in enumerate(CHEAP): show(c + ' (raw)', within(C[:, i], y, G, J))
        best = {}
        for k, X in F.items(): v = within(held_out(X, y, G, J), y, G, J); show(k, v); best[k] = np.mean(list(v.values()))
        luck = []
        for _ in range(20):
            z = y.copy()
            for g in set(G): m = np.where(G == g)[0]; z[m] = rng.permutation(z[m])
            luck.append([np.mean(list(within(held_out(X, z, G, J), z, G, J).values())) for X in F.values()])
        luck = np.array(luck); print('shuffled, 20 times: one layer mean %.2f, highest %.2f; best of the five layers, mean %.2f, highest %.2f' % (luck[:, 1:].mean(), luck[:, 1:].max(), luck[:, 1:].max(1).mean(), luck[:, 1:].max()))
if __name__ == '__main__': main(sys.argv[1:])
