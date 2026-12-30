"""recheck.py: is "work remains" really in the state at the end of the prompt? A second look at saved data (experiment 1), one row per prompt.

Every template (or family) is held out in turn. `pair` is the share of matched pairs in which the variant with work left scores higher than its finished twin (0.5 is guessing).
Text baselines: the first study's word counts, and character pieces of the whole visible prompt. Intervals resample whole templates."""

import zlib
from collections import defaultdict
import numpy as np
import probes
from capture_decisions import SITES

rng = np.random.default_rng(7)


def pieces(text, width=8192):
    v = np.zeros(width, np.float32)
    for n in (1, 2, 3, 4, 5):
        for i in range(len(text) - n + 1):
            v[zlib.crc32(text[i:i + n].encode()) % width] += 1
    v = np.log1p(v)
    return v / np.linalg.norm(v)


def load():
    rows, X, words, chars = [], [], [], []
    seen = {}
    for phase in ('fit', 'test'):
        r, v, meta, w, logit, parity = probes.load(phase, 0)
        for i, row in enumerate(r):
            if row['needed'] is None:
                continue
            ok = row['first_ok']
            if row['id'] in seen:
                seen[row['id']]['oks'].append(ok); continue
            raw = probes.json.loads((probes.RUNS / 'episodes' / f"{row['id']}-{row['seed']}.json").read_text())
            text = '\n'.join(str(m.get('content') or '') + str([c['function']['arguments'] for c in m.get('tool_calls') or []]) for m in raw['first_messages'][1:])
            m = meta[i].copy(); m[:9] = np.log1p(m[:9])
            seen[row['id']] = dict(row, oks=[ok]); rows.append(seen[row['id']]); X.append(v[i]); words.append(np.concatenate([m, w[i]])); chars.append(pieces(text))
    X = np.stack(X).astype(np.float32); X /= np.linalg.norm(X, axis=2, keepdims=True)
    return rows, X, np.stack(words), np.stack(chars)


def scores(x, y, hold):
    """Ridge on centred features, one fold for every value of `hold`."""
    out = np.zeros(len(y))
    for h in set(hold):
        te = hold == h; a = x[~te]; mu = a.mean(0); a = a - mu; g = a @ a.T; g /= np.trace(g) / len(g)
        t = (x[te] - mu) @ a.T / (np.trace(a @ a.T) / len(a)); c = y[~te].mean()
        out[te] = t @ np.linalg.solve(g + np.eye(len(g)), y[~te] - c)
    return out


def pairs(rows, s):
    by = defaultdict(dict)
    for r, v in zip(rows, s): by[r['group']][bool(r['needed'])] = (v, r['template'])
    res = defaultdict(list)
    for d in by.values():
        if len(d) == 2: res[d[True][1]].append(float(d[True][0] > d[False][0]) + .5 * (d[True][0] == d[False][0]))
    return res


def summary(res):
    t = list(res); m = lambda k: np.mean(np.concatenate([res[x] for x in k]))
    b = [m(rng.choice(t, len(t))) for _ in range(2000)]
    return m(t), np.quantile(b, .025), np.quantile(b, .975)


if __name__ == '__main__':
    rows, X, words, chars = load()
    y = np.array([float(r['needed']) for r in rows]); tpl = np.array([r['template'] for r in rows]); fam = np.array([r['family'] for r in rows])
    print(len(rows), 'prompts,', len(set(tpl)), 'templates,', len(set(fam)), 'families')
    feats = {'words (first study)': words, 'character pieces': chars, 'layer 0': X[:, 0], 'layer 7': X[:, 7], 'layer 11': X[:, 11], 'layer 15': X[:, 15], 'layer 19': X[:, 19], 'layer 23': X[:, 23], 'layer 31': X[:, 31]}
    keep = {}
    for how, hold in (('template held out', tpl), ('family held out', fam)):
        print('\n' + how)
        for n, x in feats.items():
            s = scores(x, y, hold); r = pairs(rows, s); keep[how, n] = (s, r); a, lo, hi = summary(r)
            print(f'  {n:20} pair {a:.2f} ({lo:.2f} to {hi:.2f})')
        sh = []
        for _ in range(40):
            flip = {g: rng.random() < .5 for g in {r['group'] for r in rows}}
            yy = np.array([1 - v if flip[r['group']] else v for r, v in zip(rows, y)])
            q = [dict(r, needed=bool(v)) for r, v in zip(rows, yy)]
            sh.append(summary(pairs(q, scores(X[:, 15], yy, hold)))[0])
        print('  layer 15, labels swapped inside pairs: mean %.2f, 95 %% below %.2f' % (np.nanmean(sh), np.nanquantile(sh, .95)))
    print('\nby template (template held out): layer 15 | character pieces | model\'s first action right')
    for t in sorted(set(tpl)):
        ok = [v for r in rows if r['template'] == t for v in r['oks']]
        a, b = (keep['template held out', n][1].get(t, []) for n in ('layer 15', 'character pieces'))
        print(f'  {t:20} {np.mean(a):.2f} | {np.mean(b):.2f} | {np.mean(ok):.2f}')
    err = np.array([np.mean(r['oks']) < .5 for r in rows])
    print('\nprompts where the model mostly starts wrong:', err.sum())
    for n in ('character pieces', 'layer 15', 'layer 23'):
        s = keep['template held out', n][0]; hit = (s > 0) == (y > .5)
        print(f'  {n:20} right on {hit[err].sum()} of {err.sum()} of these, {hit[~err].sum()} of {(~err).sum()} of the others')
