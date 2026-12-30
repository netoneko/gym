"""neurons.py CAPTURE BLOCKS WIDTH [--out FILE]: which single values go with a list, with stopping, and with a right stop? Fixed before the replay data was seen (docs/neuron-map-plan.md).

CAPTURE holds replay-index.jsonl, sage-stats.jsonl and states.f32 (width 12288 with `sage --neurons`, 4096 for block states).
Unit: the mean of one template's prompts in one class, so a long job does not count more. Score of a value: the share of (positive, negative) template pairs it orders, 0.5 is guessing.
Ranked on the main templates, the best 20 keep their sign and are tested once on the held-out ones. The same search on labels moved between templates shows what luck gives."""
import argparse, json
from pathlib import Path
import numpy as np

SKIP = {'closing-3', 'multi-2'}  # wording with two readings (archive: copy or move): not used for `truth`
TOP, ROUNDS = 20, 200


def load(root, n, width):
    raw = np.memmap(root / 'states.f32', dtype='<f4', mode='r'); at = 0; meta, rows = [], []
    for a, b in zip(open(root / 'replay-index.jsonl'), open(root / 'sage-stats.jsonl'), strict=True):
        e, s = json.loads(a), json.loads(b)
        for point in ('prompt', 'thinking', 'end'):
            if s['states'][point] is None: continue
            if point == 'prompt' and 'prompt' in e['points'] and e.get('visible') and e['split'] in ('main', 'heldout'):
                meta.append(e); rows.append(np.array(raw[at:at + n * width]))
            at += n * width
    assert at == len(raw)
    return meta, np.stack(rows)


def label(e, what, planned):
    seen = e['labels']['observed']; stop = seen in ('terminal', 'blocked_report')
    if what == 'task':      # first turn only, jobs in which a list was asked for
        return None if e['turn'] or e['template'].split('-')[0] in ('reply', 'single', 'finished') else {'task_add': True, 'bash': False}.get(seen)
    if what == 'belief':
        return stop
    return None if not stop or e['template'] in SKIP or e['template'].startswith('reply') else not e['labels']['work_remaining']


def units(x, y, t):
    keys = [(g, c) for g in sorted(set(t)) for c in (True, False) if ((t == g) & (y == c)).any()]
    return np.stack([x[(t == g) & (y == c)].mean(0) for g, c in keys]), np.array([c for _, c in keys])


def ranks(u):
    return (u.argsort(0).argsort(0) + 1).astype(np.float32)


def auc(u, c, order=None):
    order = ranks(u) if order is None else order; p = c.sum()
    return (order[c].sum(0) - p * (p + 1) / 2) / (p * (~c).sum())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('capture', type=Path); ap.add_argument('blocks'); ap.add_argument('width', type=int); ap.add_argument('--out', type=Path); a = ap.parse_args()
    blocks = [int(b) for b in a.blocks.split(',')]; E, X = load(a.capture, len(blocks), a.width)
    name = lambda i: f'{blocks[i // a.width]}.{i % a.width}'; rng = np.random.default_rng(5); saved = {}
    for what in ('task', 'belief', 'truth'):
        lab = [label(e, what, None) for e in E]; k = np.array([v is not None for v in lab]); y = np.array([bool(v) for v in lab]); t = np.array([e['template'] for e in E]); held = np.array([e['split'] == 'heldout' for e in E])
        m, h = k & ~held, k & held; count = lambda q: (int((q & y).sum()), int((q & ~y).sum()), len(set(t[q & y])), len(set(t[q & ~y])))
        print(f'\n{what}: main yes/no prompts and templates {count(m)}, held-out {count(h)}')
        if min(count(m)[2:]) < 4: print('  too few to rank'); continue
        u, c = units(X[m], y[m], t[m]); o = ranks(u); s = auc(u, c, o); best = np.argsort(-abs(s - .5))[:TOP]; luck = []
        for _ in range(ROUNDS): luck.append(np.sort(abs(auc(u, rng.permutation(c), o) - .5))[-TOP:].mean() + .5)
        print(f'  best {TOP} on main {.5 + abs(s[best] - .5).mean():.2f}; the same search on moved labels {np.mean(luck):.2f}, 95 % below {np.quantile(luck, .95):.2f}')
        if min(count(h)[2:]) >= 2:
            v, d = units(X[h], y[h], t[h]); r = auc(v, d); r = np.where(s > .5, r, 1 - r); other = [r[rng.choice(len(r), TOP, replace=False)].mean() for _ in range(2000)]
            z = lambda q: ((q[:, best] - u[:, best].mean(0)) / (u[:, best].std(0) + 1e-9) * np.sign(s[best] - .5)).mean(1)
            print(f'  held-out: these {TOP} {r[best].mean():.2f}, added up {auc(z(v)[:, None], d)[0]:.2f}; {TOP} random ones {np.mean(other):.2f}, 95 % below {np.quantile(other, .95):.2f}')
        else: r = np.full(len(s), np.nan); print('  held-out: too few to test')
        print('  ' + ', '.join(f'{name(i)} {"+" if s[i] > .5 else "-"} {max(s[i], 1 - s[i]):.2f}/{r[i]:.2f}' for i in best[:10]))
        saved[what] = [dict(neuron=name(i), sign=1 if s[i] > .5 else -1, main=float(max(s[i], 1 - s[i])), heldout=float(r[i])) for i in best]
    if a.out: a.out.write_text(json.dumps(saved, indent=1) + '\n')


if __name__ == '__main__':
    main()
