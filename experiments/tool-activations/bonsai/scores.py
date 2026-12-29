"""scores.py CAPTURES: the three contrasts with the statistics of ../analyze.py, stronger text baselines and transfer between arms."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analyze import balanced, permutations, predictions, scan, stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from states import Reader

PLANNED = 'l_out-15'  # half of 32 blocks, as l_out-12 is of Ministral's 26; fixed before any capture
DRAWS = 9999


def load(folder, name):
    """Rows with their states. Checks the hooks, the sums of the residual stream, the repeats and the server's token counts."""
    rows = [json.loads(l) for l in open(folder / f'{name}.rows.jsonl')]
    got = list(Reader(folder / f'{name}.states').captured())
    if len(got) != len(rows):
        raise ValueError(f'{name}: {len(got)} states for {len(rows)} rows')
    worst, first = 0.0, {}
    for r, c in zip(rows, got):
        h = c['hooks']
        if len(h) != 129 or not all(np.isfinite(x).all() for x in h.values()):
            raise ValueError('hooks')
        for i in range(32):
            size = np.abs(h[f'l_out-{i}']).max()
            worst = max(worst, np.abs(h[f'l_out-{i}'] - h[f'mid-{i}'] - h[f'ffn-{i}']).max() / size)
            if i:
                worst = max(worst, np.abs(h[f'mid-{i}'] - h[f'attn-{i}'] - h[f'l_out-{i-1}']).max() / size)
        if r['mode'] == 'decision' and r['point'] == 'before' and c['tokens'] != r['logged_tokens']:
            raise ValueError(f"{r['task']}: {c['tokens']} tokens, the server had {r['logged_tokens']}")
        r.update(c, norm=h.pop('result_norm'))
        if r.pop('repeat', None):
            if any((first[r['task']]['hooks'][k] != v).any() for k, v in h.items()):
                raise ValueError('a repeat differs')
        else:
            first[r['task']] = r
    rows = list(first.values())
    lasts = {r['last'] for r in rows}
    if len(lasts) != 1:
        raise ValueError(f'last tokens {lasts}')
    return rows, dict(rows=len(rows), residual_error=float(worst), last_token=lasts.pop(), repeats=len(got) - len(rows))


def words(texts):
    """Unit-length word counts over words of at least two texts."""
    bags = [Counter(re.findall(r"[a-z']+|\d|[^\w\s]", t.casefold())) for t in texts]
    df = Counter(w for b in bags for w in b)
    keep = [w for w, n in df.items() if n > 1]
    m = np.array([[b[w] for w in keep] for b in bags], dtype=float)
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)


def auc(x, y):
    p, n = x[y == 1], x[y == 0]
    return float(((p[:, None] > n[None]) + .5*(p[:, None] == n[None])).mean())


def analyze(rows):
    y = np.array([r['label'] for r in rows], dtype=np.int8)
    shuffles, mode = permutations(y, DRAWS), rows[0]['mode']
    col = lambda f: np.array([f(r) for r in rows], dtype=float)[:, None]
    if mode == 'decision':
        base = dict(prompt_tokens=col(lambda r: r['tokens']), result_chars=col(lambda r: r['result_chars']),
                    result_error=col(lambda r: r['result_error']), exit_not_zero=col(lambda r: r['exit_status'] != 0),
                    result_words=words([r['result'] for r in rows]),
                    prompt_words=words([r['prompt'].split('<|im_start|>user\n', 1)[1].split('</think>')[0] + r['result'] for r in rows]))
        if rows[0]['point'] == 'after':
            base['thinking_words'] = words([r['thinking'] for r in rows])
        pm, rm = np.median(base['prompt_tokens']), np.median(base['result_chars'])
        strata = [(r['tokens'] > pm, r['result_chars'] > rm, r['result_error']) for r in rows]
    elif mode == 'name':
        strata = [r['suite'] for r in rows]
        base = dict(suite=col(lambda r: r['suite'] == 'literal'))
    else:
        strata = [(r['user_backslash'], r['user_slash_word']) for r in rows]
        base = dict(literal_backslash=col(lambda r: r['user_backslash']), backslash_word=col(lambda r: r['user_slash_word']))
    conditional = permutations(y, DRAWS, strata)
    hooks = scan(rows, shuffles, conditional)
    top = max(hooks, key=lambda k: hooks[k]['ba'])
    margin = np.array([r['margin'] for r in rows])
    return dict(rows=len(rows), positives=int(y.sum()), conditional_support=len(conditional),
                baselines={k: stats(predictions(v, shuffles), shuffles) for k, v in base.items()},
                own_margin=dict(auc=auc(margin, y), greedy_call_when_called=int((margin[y == 1] > 0).sum()),
                                greedy_call_when_stopped=int((margin[y == 0] > 0).sum())),
                planned=dict(hooks[PLANNED], site=PLANNED), best=dict(hooks[top], site=top),
                by_layer={k: [round(hooks[f'{k}-{i}']['ba'], 3) for i in range(32)] for k in ('l_out', 'mid', 'attn', 'ffn')},
                hooks=hooks)


def transfer(train, test, site):
    """Fit on one arm without the task, decide the task in the other arm."""
    hit = {0: [], 1: []}
    for r in test:
        c = [np.mean([t['hooks'][site] for t in train if t['label'] == k and t['task'] != r['task']], axis=0, dtype=float) for k in (0, 1)]
        d = [np.linalg.norm(r['hooks'][site] - x) for x in c]
        hit[r['label']].append(int(d[1] < d[0]) == r['label'])
    return dict(ba=float((np.mean(hit[0]) + np.mean(hit[1]))/2), tp=sum(hit[1]), positives=len(hit[1]), tn=sum(hit[0]), negatives=len(hit[0]))


if __name__ == '__main__':
    folder, out, kept = Path(sys.argv[1]), {}, {}
    names = sys.argv[2:] or [p.name[:-7] for p in sorted(folder.glob('*.states'))]
    for name in names:
        rows, checks = load(folder, name)
        kept[name] = rows
        out[name] = dict(checks=checks, **analyze(rows))
        r = out[name]
        print(name, checks, 'positives', r['positives'], '| own margin', r['own_margin'], file=sys.stderr)
        for k, v in [*r['baselines'].items(), ('PLANNED ' + r['planned']['site'], r['planned']), ('BEST ' + r['best']['site'], r['best'])]:
            print(f"   {k:22} {v['ba']:.3f} [{v['interval'][0]:.2f} {v['interval'][1]:.2f}] tp {v['tp']} tn {v['tn']} p {v['p']:.4f}",
                  *(f"{q} {v[q]:.4f}" for q in ('conditional_p', 'max_p', 'conditional_max_p') if q in v), file=sys.stderr)
        print('   l_out by layer', *r['by_layer']['l_out'], file=sys.stderr)
    for point in ('before', 'after'):
        a, b = f'decision-bash-{point}', f'decision-bash+write-{point}'
        if a in kept and b in kept:
            for site in (PLANNED, out[a]['best']['site'], 'l_out-23', 'l_out-31'):
                out[f'transfer-{point}-{site}'] = t = dict(bash_to_write=transfer(kept[a], kept[b], site), write_to_bash=transfer(kept[b], kept[a], site))
                print('transfer', point, site, {k: (round(v['ba'], 3), v['tp'], v['positives'], v['tn'], v['negatives']) for k, v in t.items()}, file=sys.stderr)
    print(json.dumps(out, indent=1))
