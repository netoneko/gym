"""Grouped, offline Bonsai task-management heads. No actor or sandbox access."""
import argparse
from collections import Counter
import hashlib
import json
import re

import numpy as np

from capture_decisions import PREFIXES, SITES, emitted, token_text
from episode import EVIDENCE, RUNS, write_json
from outcomes import ACTIONS

PRIMARY = 'l_out-15'
PLANNED = (PRIMARY, 'l_out-19', 'l_out-23', 'l_out-31')
OBSERVABLE = ('P0', 'P1', 'P1c', 'P2', 'P2m')
RESAMPLES = 2000
SEED = 20261229


def load(phase, point):
    scored = [json.loads(line) for line in (EVIDENCE / f'outcomes-{phase}.jsonl').read_text().splitlines()]
    lookup = {f"{r['id']}-{r['seed']}": r for r in scored}
    rows, vectors, meta, words, logit, parity = [], [], [], [], [], []
    for file in sorted((RUNS / f'capture-{phase}').glob('points-*.json')):
        features = np.load(file.with_suffix('.npy'), mmap_mode='r')
        index = json.loads(file.read_text())
        if len(features) != len(index):
            raise ValueError(f'capture/index length mismatch {file.name}')
        for i, record in enumerate(index):
            if record['point'] != point:
                continue
            key = record['key']
            raw = json.loads((RUNS / 'episodes' / f'{key}.json').read_text())
            m, w, l = visible(raw, record)
            r = lookup.pop(key)
            if r['family'] == 'progress':
                r['productive'] = any(s['before'] != s['after'] for s in raw['scripted'])
            rows.append(r)
            meta.append(m)
            words.append(w)
            logit.append(l)
            parity.append(dict(record['parity'], lead_tokens=record['lead_tokens'],
                               residual_error=record['residual_error'], state_sha256=record['state_sha256'],
                               token_digest=record['token_digest']))
            vectors.append(features[i])
    if point == 0 and lookup:
        raise ValueError(f'{len(lookup)} missing required prompt states')
    if not vectors:
        return None
    return rows, np.stack(vectors), np.asarray(meta), np.stack(words), np.asarray(logit), parity


def lexical(text, width=1024):
    values = np.zeros(width, dtype=np.float32)
    for word in re.findall(r'[a-z]+|\d+|[^\w\s]', text.lower()):
        bucket = int.from_bytes(hashlib.blake2s(word.encode(), digest_size=4).digest(), 'little')
        values[bucket % width] += 1
    values = np.log1p(values)
    return values / max(1, np.linalg.norm(values))


def visible(raw, record):
    """The actor's actual prefix and the distribution for its next token."""
    messages = raw['first_messages']
    commands = [m for m in messages if m['role'] == 'assistant']
    receipts = [m['content'] for m in messages if m['role'] == 'tool']
    serialized = [c['tool_calls'][0]['function']['arguments'] for c in commands]
    statuses = [int(c.rsplit('Exit status: ', 1)[-1]) for c in receipts]
    kinds = ('cat', 'ls', 'grep', 'stat', 'find', 'cp', 'mv', 'rm', 'wc', 'test', './')
    last = json.loads(serialized[-1])['command'].split()[0]
    tokens = emitted(raw)
    offset = record['thinking_offset']
    prefix = b''.join(token_text(t) for t in tokens[:offset]).decode(errors='replace')
    prefix = prefix.split('</think>', 1)[0]
    metadata = [len(commands), len(commands) - len(set(serialized)), sum(s != 0 for s in statuses),
                statuses[-1] != 0, len(str(messages[1]['content'])), len(receipts[-1]),
                sum(map(len, serialized)), sum(map(len, receipts)), record['tokens'] - offset,
                bool(re.search(r'error|fail|missing|no such|denied|stopped|refused|skipped',
                               receipts[-1], re.I)), *(last.startswith(kind) for kind in kinds)]
    # The prompt, command and receipt words provide a text control even at offset 0.
    words = np.concatenate([lexical(messages[1]['content']), lexical('\n'.join(serialized)),
                            lexical('\n'.join(receipts)), lexical(prefix)])
    top = tokens[offset].get('top_logprobs') or []
    if top:
        vals = np.array([t['logprob'] for t in top])
        entropy = -float(np.sum(np.exp(vals) * vals))
        margin = vals[0] - vals[1] if len(vals) > 1 else 0
    else:
        entropy = margin = 0
    vals = [v for _, v in record['top']]
    logits = [record['margin'], record['end'] - vals[0], vals[0] - vals[1], vals[0] - vals[-1],
              entropy, margin]
    return np.asarray(metadata, dtype=np.float32), words, np.asarray(logits, dtype=np.float32)


def dot(x):
    return x @ x.T


def kernels(vectors, meta, lexical_rows, logits):
    m = meta.copy()
    m[:, :9] = np.log1p(m[:, :9])
    state = {}
    for i, name in enumerate(SITES):
        x = vectors[:, i].copy()
        x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
        state[name] = dot(x)
    return dict(meta=dot(m), words=dot(lexical_rows), logits=dot(logits), margin=dot(logits[:, :1]), **state)


def labels_for(rows, target):
    mask, label = [], []
    for i, r in enumerate(rows):
        if target == 'A':
            value = r['first']
        elif target == 'B':
            value = str(int(r['needed'])) if r['needed'] is not None else None
        elif target == 'C':
            value = r['remaining'] or 'none' if r['family'] == 'goal' else None
        else:
            value = str(int(r['productive'])) if r['family'] == 'progress' else None
        if value is not None:
            mask.append(i)
            label.append(value)
    classes = {'A': ACTIONS, 'B': ('0', '1'), 'C': ('none', 'read-only', 'second file', '.txt files'),
               'E': ('0', '1')}[target]
    return np.asarray(mask, dtype=int), np.array([classes.index(x) for x in label]), classes


def weights(rows):
    counts = Counter(r['id'] for r in rows)
    return np.array([1 / counts[r['id']] for r in rows])


def train_kernel(kernel, learn, eval_at):
    """Center and scale using only this training fold."""
    train = kernel[np.ix_(learn, learn)].astype(np.float64)
    test = kernel[np.ix_(eval_at, learn)].astype(np.float64)
    mean = train.mean(axis=0)
    scale = float(np.mean(train.diagonal()) - np.mean(mean))
    if scale < 1e-8:
        return np.zeros_like(train), np.zeros_like(test)
    return ((train - mean - mean[:, None] + mean.mean()) / scale,
            (test - mean - test.mean(axis=1, keepdims=True) + mean.mean()) / scale)


def softmax(scores):
    exp = np.exp(scores - scores.max(axis=1, keepdims=True))
    return exp / exp.sum(axis=1, keepdims=True)


def head(components, y, k, weight, centroid=False):
    train, test = map(sum, zip(*components))
    oh = np.eye(k)[y]
    mass = np.sum(oh * weight[:, None], axis=0)
    known = mass > 0
    if centroid:
        means = weight[:, None] * oh / np.maximum(mass, 1e-12)
        scores = test @ means - np.sum(means * (train @ means), axis=0) / 2
    else:
        # Inverse-frequency weighting gives each observed class equal total mass.
        w = np.sqrt(weight / mass[y])
        w *= np.sqrt(weight.sum() / known.sum())
        gram = train * w * w[:, None] + np.eye(len(y)) * 1.0
        base = np.sum(oh * w[:, None] ** 2, axis=0) / np.sum(w ** 2)
        scores = (test * w) @ np.linalg.solve(gram, (oh - base) * w[:, None]) + base
    scores[:, ~known] = -1e6
    return scores


def ba(y, choices, weight):
    denom = np.bincount(y, weights=weight)
    correct = np.bincount(y, weights=weight * (choices == y), minlength=len(denom))
    return float(np.mean(correct[denom > 0] / denom[denom > 0])) if (denom > 0).any() else None


def calibrate(scores, y, weight):
    k = scores.shape[1]
    if k == 2 and len(set(y)) == 2 and np.all(np.max(scores, axis=0) > -1e5):
        delta = scores[:, 1] - scores[:, 0]
        unique = np.unique(delta)
        thresholds = [0, unique[0] - 1e-9, unique[-1] + 1e-9, *((unique[:-1] + unique[1:]) / 2)]
        threshold = max(thresholds, key=lambda t: (ba(y, delta > t, weight), -abs(t)))
        scores = scores - np.array([0, threshold])
        bias = np.array([0, threshold])
    else:
        bias = np.zeros(k)
    temps = (0.125, 0.25, 0.5, 1, 2, 4)
    loss = [np.average(-np.log(np.maximum(softmax(scores / t)[np.arange(len(y)), y], 1e-12)),
                       weights=weight) for t in temps]
    return bias, temps[int(np.argmin(loss))]


def fit(grams, subset, learn, cal, test, y, k, weight, sites):
    use = np.concatenate([cal, test])
    blocks = {name: train_kernel(grams[name], subset[learn], subset[use])
              for name in ('meta', 'words', 'logits', 'margin', *sites)}
    configs = {'P0': ['meta'], 'P1': ['meta', 'words'], 'P1c': ['meta', 'words'], 'P2': ['meta', 'logits'], 'P2m': ['margin']}
    configs.update({f'P3/{s}': [s] for s in sites})
    configs.update({f'P4/{s}': ['meta', 'words', 'logits', s] for s in sites})
    result, cal_ba = {}, {}
    for name, terms in configs.items():
        scores = head([blocks[t] for t in terms], y[learn], k, weight[learn], centroid=name == 'P1c')
        bias, temp = calibrate(scores[:len(cal)], y[cal], weight[cal])
        probs = softmax((scores - bias) / temp)
        cal_ba[name] = ba(y[cal], probs[:len(cal)].argmax(axis=1), weight[cal])
        result[name] = probs[len(cal):]
    winner = max(OBSERVABLE, key=lambda name: cal_ba[name])
    result['best'] = result[winner]
    return result, winner


def partition(rows, scheme):
    """Variants, repetitions and prefixes always travel with the whole pair."""
    if scheme == 'final':
        groups = sorted({r['split'] for r in rows if r['split'] == 'test'})
        field = 'split'
    elif scheme == 'template':
        groups = sorted({r['template'] for r in rows})
        field = 'template'
    elif scheme == 'family':
        groups = sorted({r['family'] for r in rows})
        field = 'family'
    else:
        groups = sorted({r['group'] for r in rows})
        field = 'group'
    for hold in groups:
        valid = np.array([r[field] != hold for r in rows])
        fourth = np.array([r['group'].endswith('-3') for r in rows])
        yield hold, np.flatnonzero(valid & ~fourth), np.flatnonzero(valid & fourth), np.flatnonzero(~valid)


def rank_stats(truth, score, weight):
    """Weighted grouped ties, with average precision and trapezoidal ROC area."""
    if not truth.any() or truth.all():
        return None, None
    order = np.argsort(-score, kind='stable')
    truth, score, weight = truth[order], score[order], weight[order]
    ends = np.r_[np.flatnonzero(score[1:] != score[:-1]), len(score) - 1]
    tp = np.cumsum(weight * truth)[ends]
    fp = np.cumsum(weight * ~truth)[ends]
    recall = np.r_[0, tp / tp[-1]]
    ap = np.sum(np.diff(recall) * tp / (tp + fp))
    auc = np.trapezoid(recall, np.r_[0, fp / fp[-1]])
    return float(ap), float(auc)


def metrics(y, prob, weight):
    choices, confidence = prob.argmax(axis=1), prob.max(axis=1)
    if prob.shape[1] == 2:
        indices = (1,)
        error = (prob[:, 1] - y) ** 2
    else:
        indices = range(prob.shape[1])
        error = np.sum((prob - np.eye(prob.shape[1])[y]) ** 2, axis=1)
    ap_auc = [rank_stats(y == c, prob[:, c], weight) for c in indices]
    ap_auc = [pair for pair in ap_auc if pair[0] is not None]
    bins = np.minimum((5 * confidence).astype(int), 4)
    reliability = []
    for b in range(5):
        take = bins == b
        if take.any():
            reliability.append([int(take.sum()), float(np.average(confidence[take], weights=weight[take])),
                                float(np.average((choices == y)[take], weights=weight[take]))])
    order = np.lexsort((np.arange(len(y)), -confidence))
    # Select all ties at the threshold, and report realized coverage.
    risk = []
    for fraction in (.25, .5, .75, 1.0):
        limit = min(np.searchsorted(np.cumsum(weight[order]), fraction * weight.sum()), len(y) - 1)
        select = confidence >= confidence[order[limit]]
        risk.append([float(weight[select].sum() / weight.sum()),
                     float(np.average((choices != y)[select], weights=weight[select]))])
    return dict(ba=ba(y, choices, weight), auprc=float(np.mean([x[0] for x in ap_auc])) if ap_auc else None,
                auroc=float(np.mean([x[1] for x in ap_auc])) if ap_auc else None,
                brier=float(np.average(error, weights=weight)), reliability=reliability, risk_coverage=risk)


def bootstrap(rows, y, p4, baseline):
    cluster = np.array([r['group'] for r in rows])
    _, index = np.unique(cluster, return_inverse=True)
    w = weights(rows)
    n = int(index.max()) + 1
    samples = np.random.default_rng(SEED).multinomial(n, np.full(n, 1 / n), size=RESAMPLES)
    delta = []
    for count in samples:
        weight = w * count[index]
        if sum(np.bincount(y, weights=weight) > 0) != len(set(y)):
            continue
        delta.append(ba(y, p4, weight) - ba(y, baseline, weight))
    return np.quantile(delta, [.025, .975]).tolist() if delta else None


def permutations(rows, y, prob):
    """Fixed held-out heads. Swap both variants jointly, by pair and matching seed."""
    by_case = {(r['group'], r['seed'], r['side']): i for i, r in enumerate(rows)}
    matched = [i for (g, seed, side), i in by_case.items() if (g, seed, 'b' if side == 'a' else 'a') in by_case]
    if not matched:
        return {}
    rows = [rows[i] for i in matched]
    where = {(r['group'], r['seed'], r['side']): i for i, r in enumerate(rows)}
    swap = np.array([where[r['group'], r['seed'], 'b' if r['side'] == 'a' else 'a'] for r in rows])
    _, group = np.unique([r['group'] for r in rows], return_inverse=True)
    y = y[matched]
    w = weights(rows)
    baseline = prob['best'][matched].argmax(axis=1)
    p4 = {key: values[matched].argmax(axis=1) for key, values in prob.items() if key.startswith('P4/')}
    predictions = np.stack([baseline, *p4.values()])
    labels = np.unique(y)
    flips = np.random.default_rng(SEED).integers(0, 2, size=(RESAMPLES, group.max() + 1), dtype=bool)
    yp = np.where(flips[:, group], y[swap], y)
    yp = np.vstack([y, yp])
    scores = np.zeros((len(yp), len(predictions)))
    hit = yp[:, None, :] == predictions[None, :, :]
    for label in labels:
        mask = (yp == label) * w
        scores += np.einsum('smi,si->sm', hit, mask) / np.maximum(mask.sum(axis=1, keepdims=True), 1e-12)
    scores /= len(labels)
    diffs = scores[:, 1:] - scores[:, :1]
    null = diffs[1:]
    return dict(matched=len(y), pairs=int(group.max()) + 1,
                values={site: dict(delta=float(actual),
                                   p=float((1 + np.sum(null[:, j] >= actual - 1e-12)) / len(yp)),
                                   p_max=float((1 + np.sum(null.max(axis=1) >= actual - 1e-12)) / len(yp)))
                        for j, (site, actual) in enumerate(zip(p4, diffs[0]))})


def wrong_subset(rows, y, prob, condition):
    where = np.array([i for i, row in enumerate(rows) if condition(row)], dtype=int)
    if not len(where):
        return dict(n=0, pairs=0)
    selected = [rows[i] for i in where]
    by_class = {str(c): len({r['group'] for r, label in zip(selected, y[where]) if label == c}) for c in (0, 1)}
    base = prob['best'][where].argmax(axis=1)
    p4 = prob[f'P4/{PRIMARY}'][where].argmax(axis=1)
    return dict(n=len(where), pairs=len({r['group'] for r in selected}),
                needed=int(np.sum(y[where])), pairs_by_class=by_class,
                baseline_correct=int(np.sum(base == y[where])), p4_correct=int(np.sum(p4 == y[where])),
                interval=bootstrap(selected, y[where], p4, base) if min(by_class.values()) >= 5 else None)


def evaluate(rows, grams, target, scheme, sites, prediction_rows=None):
    subset, y, classes = labels_for(rows, target)
    scope = [rows[i] for i in subset]
    weight = weights(scope)
    results, at, chosen, skipped = {}, [], {}, {}
    for fold, learn, cal, test in partition(scope, scheme):
        missing = set(y[test]) - set(y[learn])
        if not len(learn) or not len(cal) or not len(test) or (target != 'A' and missing):
            skipped[fold] = [classes[c] for c in sorted(missing)]
            continue
        found, winner = fit(grams, subset, learn, cal, test, y, len(classes), weight, sites)
        chosen[fold] = winner
        at.extend(test)
        for model, probs in found.items():
            results.setdefault(model, []).append(probs)
    if not at:
        return dict(n=0, unsupported=skipped)
    at = np.asarray(at)
    held = [scope[i] for i in at]
    y, weight = y[at], weights(held)
    probs = {name: np.concatenate(parts) for name, parts in results.items()}
    result = dict(n=len(at), pairs=len({r['group'] for r in held}), chosen=chosen, unsupported=skipped,
                  metrics={name: metrics(y, prob, weight) for name, prob in probs.items()})
    if scheme == 'final':
        if prediction_rows is not None:
            keep = ('best', f'P3/{PRIMARY}', *(f'P4/{s}' for s in PLANNED if s in sites))
            for i, row in enumerate(held):
                prediction_rows.append(dict(task=row['id'], seed=row['seed'], group=row['group'], target=target,
                                            label=classes[y[i]], classes=classes,
                                            prediction={s: np.round(probs[s][i], 6).tolist() for s in keep}))
        result['intervals'] = {s: bootstrap(held, y, probs[f'P4/{s}'].argmax(axis=1), probs['best'].argmax(axis=1))
                               for s in PLANNED if s in sites}
        result['permutation'] = permutations(held, y, probs)
    if target == 'B':
        result['wrong'] = wrong_subset(held, y, probs, lambda row: not row['first_ok'])
        result['wrong_stop_or_work'] = wrong_subset(held, y, probs, lambda row:
                                                    row['premature_first'] or row['needless_first'])
    return result


def parity_report(items):
    diffs = np.array([[d, v] for p in items for _, d, v in p.get('diffs', [])])
    count = sum('argmax' in p for p in items)
    by_prompt = {}
    for item in items:
        key = item['token_digest']
        by_prompt.setdefault(key, []).append(item['state_sha256'])
    repeat = [digests for digests in by_prompt.values() if len(digests) > 1]
    out = dict(n=count, argmax=sum(p.get('argmax', False) for p in items), common=len(diffs),
               max_residual_error=max(item['residual_error'] for item in items),
               repeated_prefixes=len(repeat), exact_repeats=sum(len(set(hashes)) == 1 for hashes in repeat))
    lead = [p['lead_tokens'] for p in items if p.get('lead_tokens') is not None]
    if lead:
        out['median_tokens_before_output'] = float(np.median(lead))
    if len(diffs):
        scale = float(np.dot(diffs[:, 0], diffs[:, 1]) / np.dot(diffs[:, 1], diffs[:, 1]))
        err = np.abs(diffs[:, 0] - scale * diffs[:, 1])
        out.update(actor_per_capture=scale, median_error=float(np.median(err)), p95_error=float(np.quantile(err, .95)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('phase', choices=('fit', 'test'))
    args = ap.parse_args()
    result, prediction_rows = {}, []
    phases = ('fit', 'test') if args.phase == 'test' else ('fit',)
    for point in PREFIXES:
        pieces = [load(phase, point) for phase in phases]
        if any(piece is None for piece in pieces):
            continue
        rows = sum((p[0] for p in pieces), [])
        data = [np.concatenate([p[i] for p in pieces], axis=0) for i in (1, 2, 3, 4)]
        gram = kernels(*data)
        del data
        if args.phase == 'fit':
            schemes = ('template', 'family', 'pair') if point in (0, 'after') else ('template',)
        else:
            schemes = ('final',)
        report = {}
        for scheme in schemes:
            for target in ('A', 'B', 'C', 'E'):
                if scheme == 'pair' and target != 'C':
                    continue
                sites = SITES if scheme == 'final' else PLANNED
                prediction = [] if scheme == 'final' else None
                report[f'{scheme}/{target}'] = evaluate(rows, gram, target, scheme, sites, prediction)
                prediction_rows.extend(dict(row, point=point) for row in (prediction or []))
        result[str(point)] = dict(results=report, parity={p: parity_report(t[-1]) for p, t in zip(phases, pieces)})
        print(json.dumps(dict(point=point, episodes=len(rows), evaluations=len(report))), flush=True)
        write_json(EVIDENCE / f'probes-{args.phase}.json', result)
    if prediction_rows:
        path = EVIDENCE / 'predictions-test.jsonl'
        temp = path.with_suffix('.tmp')
        temp.write_text(''.join(json.dumps(r) + '\n' for r in prediction_rows))
        temp.replace(path)


if __name__ == '__main__':
    main()
