"""map.py CAPTURE [--test]: where in the model the six operations can be told apart. Needs numpy. Fixed before the test families were looked at.

Search (12 families, plain names, single requests): for each part of each layer and each place, a ridge classifier learns the operation from eleven
families and is asked about the twelfth. The score is the share right of six. The two seeds of a case count half each. Controls, in the same way:
  shuffled  the six operations are exchanged within each family, 200 times; the best score of ALL parts and places in each shuffle gives the limit
  text      the words of the request, and those the model has written so far, instead of values
  random    the same number of values from random coordinates of the best part
  names     learned with plain names, asked about ticket_ and fn_ names, again on a family that was not learned
Neurons: how far a neuron is above the family's other five requests, as a t over families; the limit is the best of all neurons in each shuffle.
--test    learn on all search families with what search.json chose, and ask the eight test families once."""
import json, re, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import cases

C = Path(sys.argv[1]); OUT = C / 'search.json'; OPS = cases.INTENTS
head = json.loads(open(C / 'out.jsonl').readline()); taps, widths = head['taps'], head['widths']; start = np.cumsum([0] + widths)
index = {r['id']: r for r in map(json.loads, open(C / 'index.jsonl'))}; given = {r['id']: r for r in map(json.loads, open(C / 'input.jsonl'))}
at = {r['id']: r for r in map(json.loads, open(C / 'out.jsonl')) if 'id' in r}
raw = np.memmap(C / 'values.f32', '<f4', 'r'); ask = {c['id']: c['request'] for c in cases.build()}
PLACES = ['prompt', 'think4', 'think8', 'think16', 'closed', 'marker']; rng = np.random.default_rng(20261230)

def runs(split, names): return [r for r in index.values() if r['split'] == split and r['names'] in names and r['intent'] in OPS]
def values(rows, place, tap):
    k = taps.index(tap); w = start[-1]
    return np.stack([raw[at[r['id']]['offset'] // 4 + r['at'].index(r['places'][place]) * w + start[k]:][:widths[k]] for r in rows]).astype(np.float32)
def words(rows, place):
    bags = []
    for r in rows:
        b = {'q ' + w for w in re.findall(r"\w+", ask[r['case']].lower())} | {f't {t}' for t in given[r['id']]['output'][:r['places'][place]]}; bags.append(b)
    V = {w: i for i, w in enumerate(sorted(set().union(*bags)))}; X = np.zeros((len(rows), len(V)))
    for i, b in enumerate(bags): X[i, [V[w] for w in b]] = 1
    return X
def weigh(rows): n = {}; [n.__setitem__(r['case'], n.get(r['case'], 0) + 1) for r in rows]; return np.array([1 / n[r['case']] for r in rows])
def answer(X, train, test):
    """A matrix that turns the +1/-1 of the learned rows into scores for the asked ones."""
    m, s = X[train].mean(0), X[train].std(0) + 1e-6; A, B = (X[train] - m) / s, (X[test] - m) / s; K = A @ A.T; n = len(train)
    return B @ A.T @ np.linalg.inv(K + 0.1 * np.trace(K) / n * np.eye(n))
def lofo(X, rows, asked=None):
    """[(asked rows, learned rows, matrix)] with each family left out."""
    fam = np.array([r['family'] for r in rows]); plain = np.array([r['names'] == 'plain' for r in rows]); out = []
    for f in sorted(set(fam)):
        tr = np.where((fam != f) & plain)[0]; te = np.where((fam == f) & (plain if asked is None else ~plain))[0]
        if len(te): out.append((te, tr, answer(X, tr, te)))
    return out
def score(folds, y, w):
    good = total = 0.
    for te, tr, M in folds: p = (M @ (2. * np.eye(6)[y[tr]] - 1)).argmax(1); good += (w[te] * (p == y[te])).sum(); total += w[te].sum()
    return good / total
def shuffled(rows, y):
    new = y.copy()
    for f in {r['family'] for r in rows}: p = rng.permutation(6); k = [i for i, r in enumerate(rows) if r['family'] == f]; new[k] = p[y[k]]
    return new
def label(rows): return np.array([OPS.index(r['intent']) for r in rows])
def have(rows, place): return [r for r in rows if place in r['places']]
def neuron_t(X, rows, y):
    """[operation, neuron]: t over families of its value minus the mean of the other five."""
    fam = sorted({r['family'] for r in rows}); f = np.array([fam.index(r['family']) for r in rows]); M = np.zeros((len(fam), 6, X.shape[1]))
    for i in range(len(fam)):
        for o in range(6): M[i, o] = X[(f == i) & (y == o)].mean(0)
    D = (M - M.mean(1, keepdims=True)) * 1.2; return D.mean(0) / (D.std(0, ddof=1) / len(fam) ** .5 + 1e-3)

def search(i):
    """One place: scores of all parts, the best of each shuffle, the text, the neurons."""
    global rng
    place = PLACES[i]; rng = np.random.default_rng(20261230 + i); rows0 = runs('search', ['plain', 'ticket', 'blank']); best = np.zeros(200); sites = []
    rows = have(rows0, place); pr = [i for i, r in enumerate(rows) if r['names'] == 'plain']; y, w = label(rows), weigh(rows); ys = [shuffled(rows, y) for _ in range(200)]
    # A place is used only where all six operations have it in most families.
    cover = min(sum(1 for f in {r['family'] for r in rows0} if any(rows[i]['family'] == f and y[i] == o for i in pr)) for o in range(6)); n = dict(plain=len(pr), other=len(rows) - len(pr), least_families=cover)
    if cover < 10: return place, n, None, [], best, None
    T = words(rows, place); text = dict(plain=score(lofo(T, rows), y, w), names=score(lofo(T, rows, 1), y, w))
    for tap in taps:
        X = values(rows, place, tap); F = lofo(X, rows); s = score(F, y, w); sh = np.array([score(F, q, w) for q in ys]); best = np.maximum(best, sh)
        sites.append(dict(place=place, tap=tap, plain=s, names=score(lofo(X, rows, 1), y, w), shuffled_mean=sh.mean()))
    rows = [rows[i] for i in pr]; y = label(rows); full = {f for f in {r['family'] for r in rows} if len({r['intent'] for r in rows if r['family'] == f}) == 6}; rows = [r for r in rows if r['family'] in full]; y = label(rows)
    ys = [shuffled(rows, y) for _ in range(40)]; mx = np.zeros(40); found = []
    for tap in taps:
        if not tap.startswith('ffn_swiglu'): continue
        X = values(rows, place, tap); t = neuron_t(X, rows, y); mx = np.maximum(mx, [np.abs(neuron_t(X, rows, q)).max() for q in ys])
        for o in range(6): found += [(float(abs(t[o, n])), float(t[o, n]), OPS[o], tap, int(n)) for n in np.argsort(-np.abs(t[o]))[:40]]
    lim = float(np.quantile(mx, .95)); keep = sorted((f for f in found if f[0] > lim), reverse=True)
    return place, n, text, sites, best, dict(place=place, families=len(full), limit=lim, above={o: sum(f[2] == o for f in keep) for o in OPS}, top={o: [f[1:2] + f[3:] for f in keep if f[2] == o][:12] for o in OPS})

if '--test' not in sys.argv:
    res = {'sites': [], 'text': {}, 'n': {}, 'neurons': []}; best = np.zeros(200); rows0 = runs('search', ['plain', 'ticket', 'blank'])
    with Pool(6) as pool:
        for place, n, text, sites, b, neurons in pool.imap(search, range(len(PLACES))):
            res['n'][place] = n
            if text: res['text'][place] = text; res['sites'] += sites; best = np.maximum(best, b); res['neurons'].append(neurons)
    res['limit_95'] = float(np.quantile(best, .95)); top = max(res['sites'], key=lambda s: (s['plain'], s['names'])); res['chosen'] = {p: max((s for s in res['sites'] if s['place'] == p), key=lambda s: (s['plain'], s['names'])) for p in res['text']}
    place = 'prompt'; rows = have(rows0, place); y, w = label(rows), weigh(rows); X = values(rows, place, res['chosen'][place]['tap'])
    res['random'] = {n: float(np.mean([score(lofo(X[:, rng.choice(X.shape[1], n, replace=False)], rows), y, w) for _ in range(10)])) for n in (4, 16, 64, 256)}
    OUT.write_text(json.dumps(res, indent=1))
    print('places', res['n']); print('limit (best of all in a shuffle, 95%)', round(res['limit_95'], 3)); print('text', res['text'])
    for p, s in res['chosen'].items(): print(p, {k: v if isinstance(v, str) else round(v, 3) for k, v in s.items()})
    print('random coordinates', res['random'])
    for n in res['neurons']: print(n['place'], 'families', n['families'], 'limit', round(n['limit'], 1), 'above', n['above']); [print('  ', o, n['top'][o][:4]) for o in OPS]
else:
    res = json.loads(OUT.read_text()); final = {}
    for place, s in res['chosen'].items():
        tr = have(runs('search', ['plain']), place); y = label(tr); row = {'tap': s['tap']}
        for names in (['plain'], ['ticket'], ['blank']):
            te = have(runs('test', names), place); q, w = label(te), weigh(te)
            for kind, X in (('values', np.concatenate([values(tr, place, s['tap']), values(te, place, s['tap'])])), ('text', words(tr + te, place))):
                p = (answer(X, np.arange(len(tr)), np.arange(len(tr), len(X))) @ (2. * np.eye(6)[y] - 1)).argmax(1); row[f'{names[0]} {kind}'] = float((w * (p == q)).sum() / w.sum())
                if names == ['plain'] and kind == 'values': row['each'] = {o: float((w * (p == q))[q == i].sum() / w[q == i].sum()) for i, o in enumerate(OPS)}
            row[f'{names[0]} runs'] = len(te)
        final[place] = row
    neurons = []
    for n in res['neurons']:
        rows = have(runs('test', ['plain']), n['place']); fam = {r['family'] for r in rows}; full = {f for f in fam if len({r['intent'] for r in rows if r['family'] == f}) == 6}; rows = [r for r in rows if r['family'] in full]; y = label(rows)
        for o in OPS:
            for t, tap, k in n['top'][o]: neurons.append(dict(place=n['place'], op=o, tap=tap, neuron=k, search_t=t, test_t=float(neuron_t(values(rows, n['place'], tap)[:, [k]], rows, y)[OPS.index(o), 0]), families=len(full)))
    (C / 'test.json').write_text(json.dumps(dict(places=final, neurons=neurons), indent=1)); [print(p, r) for p, r in final.items()]
    print('neurons with the same sign:', sum(n['search_t'] * n['test_t'] > 0 for n in neurons), 'of', len(neurons), '; |t| above 3:', sum(n['search_t'] * n['test_t'] > 0 and abs(n['test_t']) > 3 for n in neurons))
