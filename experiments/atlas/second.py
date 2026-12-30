"""second.py CAPTURE: does the whole state at the end of the prompt know whether work remains? Fixed before the held-out runs were seen.

fit.py reads a sparse direction added to the baselines, with one threshold. Here: a plain ridge on the whole state of one block, alone.
Measure: inside one template, the share of pairs (one prompt with work remaining, one with none) that the score puts in the right order; templates weigh the same.
0.5 is guessing. Main templates: four grouped folds. Held-out templates: fitted on all main ones, scored once. Block 15 is the primary one.
The number of the turn alone orders many pairs, so the comparison that counts is state against `counts` and `counts+words+logits`, on the same pairs."""
import sys
from pathlib import Path
import numpy as np
import fit

rng = np.random.default_rng(11)
BLOCKS = (15, 19, 23, 31)


def gram_ridge(a, y, b):
    mu = a.mean(0); a = a - mu; g = a @ a.T; s = np.trace(g) / len(g)
    return (b - mu) @ a.T / s @ np.linalg.solve(g / s + np.eye(len(g)), y - y.mean())


def standard(a, b):
    m, s = a.mean(0), a.std(0); s[s < 1e-6] = 1
    return (a - m) / s, (b - m) / s


def order(y, s, groups):
    out = {}
    for g in sorted(set(groups)):
        p, n = s[(groups == g) & y], s[(groups == g) & ~y]
        if len(p) and len(n):
            out[g] = float(np.mean((p[:, None] > n) + .5 * (p[:, None] == n)))
    return out


def line(name, res, base=None):
    k = list(res); v = np.array([res[x] for x in k]); i = rng.integers(len(k), size=(4000, len(k)))
    text = f'{name:22} {v.mean():.2f} ({np.quantile(v[i].mean(1), .025):.2f} to {np.quantile(v[i].mean(1), .975):.2f})'
    if base:
        d = v - np.array([base[x] for x in k]); text += f'   against counts {d.mean():+.2f} ({np.quantile(d[i].mean(1), .025):+.2f} to {np.quantile(d[i].mean(1), .975):+.2f})'
    print('  ' + text)


entries, V = fit.load(Path(sys.argv[1]), BLOCKS)
take = [i for i, e in enumerate(entries) if 'prompt' in e['points'] and e['split'] in ('main', 'heldout') and e['labels']['work_remaining'] is not None]
E = [entries[i] for i in take]; X = np.asarray(V[take], np.float64); X /= np.linalg.norm(X, axis=2, keepdims=True)
y = np.array([bool(e['labels']['work_remaining']) for e in E]); t = np.array([e['template'] for e in E]); main = np.array([e['split'] == 'main' for e in E])
F = [np.asarray(a) for a in zip(*map(fit.features, E))]
feats = {'counts': F[0], 'counts+words': F[1], 'counts+words+logits': F[3], **{f'block {b}': X[:, i] for i, b in enumerate(BLOCKS)}}
S = {}
for name, x in feats.items():
    s = np.zeros(len(y)); state = name.startswith('block')
    parts = [(np.flatnonzero(main)[a], np.flatnonzero(main)[b]) for a, b in fit.folds(t[main])] + [(np.flatnonzero(main), np.flatnonzero(~main))]
    for a, b in parts:
        u, w = (x[a], x[b]) if state else standard(x[a], x[b]); s[b] = gram_ridge(u, y[a].astype(float), w)
    S[name] = s
for label, m in (('main templates, folds', main), ('held-out templates', ~main)):
    base = order(y[m], S['counts'][m], t[m]); print(f'{label}: {m.sum()} prompts, {y[m].sum()} with work remaining, {len(base)} templates with both')
    for name in S: line(name, order(y[m], S[name][m], t[m]), base if name != 'counts' else None)
    null = []
    for k in range(200):
        shift = y.copy()
        for g in set(t[m]):
            i = np.flatnonzero(m & (t == g)); shift[i] = np.roll(y[i], rng.integers(0, len(i)))
        r = order(shift[m], S['block 15'][m], t[m]); null.append(np.mean(list(r.values())))
    print(f'  block 15, labels rolled inside templates: 95 % below {np.quantile(null, .95):.2f}')
stop = np.array([e['labels']['observed'] in ('terminal', 'blocked_report') for e in E])
for label, bad in (('stopped although work remained', stop & y), ('went on with commands though nothing remained', ~stop & ~y & np.array([e['labels']['observed'] == 'bash' for e in E]))):
    print(f'{label}: {bad.sum()} prompts in {len(set(t[bad]))} templates')
    for name in ('counts', 'block 15', 'block 23'):
        print(f'  {name:10} right about the work on {int(((S[name] > 0) == y)[bad].sum())}, and on {np.mean(((S[name] > 0) == y)[~bad]):.0%} of all others')
