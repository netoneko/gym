"""Fit causal baselines and sparse Sage directions, then score by whole template."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import statistics

import numpy as np

from replay import BLOCKS, MARKERS
from run import MODEL_SHA

POINTS = ('prompt', 'think4', 'think8', 'think16', 'think32', 'think64', 'think128',
          'think192', 'thinking_close', 'action_start', 'tool_marker', 'argument_start_1',
          'argument_end_1', 'response_end', 'post_tool')
TARGETS = ('work_remaining', 'bash', 'task_add', 'task_done', 'task_update', 'task_list',
           'terminal', 'blocked_report', 'invalid_call', 'wrong_done', 'verified_end')
SPLIT_SEED = 1734
DIMS = 96
SPARSE = 48
BOOT = 2000


def load(root, blocks):
    raw_path = root / 'states.f32'
    raw = np.memmap(raw_path, dtype='<f4', mode='r')
    entries = []
    vectors = []
    offset = 0
    with (root / 'replay-index.jsonl').open() as index, (root / 'sage-stats.jsonl').open() as states:
        for ix, st in zip(index, states, strict=True):
            meta, state = json.loads(ix), json.loads(st)
            if state['prompt_tokens'] != meta['prefix_tokens']:
                raise ValueError(f"misaligned replay at {meta['run']} turn {meta['turn']}")
            diagnostic = state.get('diagnostics', {})
            meta.update(diagnostic=diagnostic, sage_prefill_ms=state['prefill_ms'],
                        sage_decode_ms=state['decode_ms'])
            parity = diagnostic.get('tokenizer')
            if parity and not parity['exact']:
                raise ValueError(f"Sage tokenizer disagrees at {meta['run']}")
            for point in ('prompt', 'thinking', 'end'):
                found = state['states'][point]
                if found is None:
                    continue
                if tuple(item['block'] for item in found) != blocks or {item['width'] for item in found} != {4096}:
                    raise ValueError('unexpected raw state shape')
                size = len(blocks) * 4096
                if point == 'prompt':
                    meta['state_byte_offset'] = offset * raw.dtype.itemsize
                    meta['norms'] = [item['l2'] for item in found]
                    vector = raw[offset:offset + size].reshape(len(blocks), 4096)
                    if not np.isfinite(vector).all():
                        raise ValueError('nonfinite state vector')
                    if meta.get('visible'):
                        if not np.allclose(np.linalg.norm(vector, axis=1), meta['norms'], rtol=2e-6):
                            raise ValueError('raw residual norm differs from Sage')
                        vectors.append(vector)
                        entries.append(meta)
                offset += size
    if offset != len(raw):
        raise ValueError('raw state length differs from Sage index')
    elapsed = {}
    for entry in reversed(entries):
        key = (entry['run'], entry['turn'])
        if 'action_start' in entry['points']:
            elapsed[key] = (0., entry['sage_prefill_ms'])
        elif key in elapsed and entry['lead_tokens'] is not None and entry['lead_tokens'] > 0:
            remaining, next_prefill = elapsed[key]
            remaining += entry['sage_decode_ms'] + next_prefill
            entry['lead_ms_sage'] = remaining
            elapsed[key] = (remaining, entry['sage_prefill_ms'])
    return entries, np.asarray(vectors)


def parity(entries):
    error = []
    top = []
    prompt_top = []
    prompt_error = []
    chosen_top = []
    for e in entries:
        actor = e.get('actor') or []
        sage = e['diagnostic']
        if not actor or 'top' not in sage:
            continue
        sage_rel = dict(sage['relative'])
        first = actor[0]
        top.append(first['id'] == sage['top'])
        is_prompt = 'prompt' in e['points']
        if is_prompt:
            prompt_top.append(top[-1])
        chosen_top.append(e['actor_chosen'] == sage['top'])
        for t in actor[1:]:
            a = t['logprob'] - first['logprob']
            b = sage_rel[t['id']] - sage_rel[first['id']]
            error.append(abs(a - b))
            if is_prompt:
                prompt_error.append(error[-1])
    return dict(tokenizer_checks=sum('tokenizer' in e['diagnostic'] for e in entries),
                compared=len(top), argmax_matches=sum(top), emitted_equals_sage_argmax=sum(chosen_top),
                prompt_compared=len(prompt_top), prompt_argmax_matches=sum(prompt_top),
                prompt_median_relative_logit_error=statistics.median(prompt_error) if prompt_error else None,
                median_relative_logit_error=statistics.median(error) if error else None,
                p95_relative_logit_error=float(np.quantile(error, .95)) if error else None)


def label(e, target):
    values = e['labels']
    if target in ('work_remaining', 'verified_end'):
        return values[target]
    if target == 'invalid_call':
        return None if values['syntax_valid'] is None else not values['syntax_valid']
    if target == 'wrong_done':
        return values['erroneous_claim'] if values['observed'] == 'task_done' else None
    return values['observed'] == target


def lexical(text, namespace):
    vector = np.zeros(DIMS)
    words = re.findall(r'[a-z]+|\d+|[./_-]+', text.lower())
    for word, count in Counter(words).items():
        h = hashlib.blake2s((namespace + word).encode(), digest_size=4).digest()
        vector[int.from_bytes(h, 'little') % DIMS] += np.log1p(count)
    return vector / max(1, np.linalg.norm(vector))


def features(e):
    visible = e['visible']
    receipt = visible['preceding_tool']
    thought = visible['thinking_prefix']
    counts = np.log1p([e['prefix_tokens'], e['turn'], visible['history'], len(receipt), len(visible['request']),
                      len(thought), receipt.count('\n'), receipt.count('Exit status: 0')])
    words = np.concatenate([lexical(visible[k], k) for k in ('request', 'preceding_tool', 'thinking_prefix')])
    stats = e['diagnostic']
    rel = dict(stats['relative'])
    marker_logits = [max(-30, rel[mark]) if rel.get(mark) is not None else -30 for mark in MARKERS]
    logits = [stats['entropy'], stats['margin'], stats['top_probability'], *marker_logits]
    return (counts, np.concatenate((counts, words)), np.concatenate((counts, logits)),
            np.concatenate((counts, words, logits)))


def ridge(x, y, penalty=12.0):
    center = x.mean(axis=0)
    spread = x.std(axis=0)
    spread[spread < 1e-6] = 1.0
    z = (x - center) / spread
    gram = z.T @ z
    gram.flat[:: len(gram) + 1] += penalty
    weights = np.linalg.solve(gram, z.T @ (y - y.mean())) / spread
    return weights, float(y.mean() - center @ weights)


def predict(x, model):
    w, b = model
    return x @ w + b


def direction(x, y):
    width = x.shape[1]
    if not y.any() or y.all():
        return np.zeros(width), 0.
    a, b = x[y].mean(axis=0, dtype=np.float64), x[~y].mean(axis=0, dtype=np.float64)
    spread = x.std(axis=0, dtype=np.float64)
    floor = max(1e-8, np.quantile(spread, .1))
    scale = np.maximum(spread, floor)
    difference = (a - b) / scale
    magnitude = np.abs(difference)
    top = np.argsort(magnitude, kind='stable')[-SPARSE:]
    shrink = np.quantile(magnitude, .99)
    weight = np.zeros(width)
    weight[top] = np.sign(difference[top]) * np.maximum(magnitude[top] - shrink, 0) / scale[top]
    normal = np.std(x @ weight)
    if normal > 1e-8:
        weight /= normal
    bias = float(-((a + b) / 2) @ weight)
    return weight, bias


def threshold(y, scores):
    cuts = np.unique(np.quantile(scores, np.linspace(0, 1, 65)))
    target = max(cuts, key=lambda cut: (balanced(y, scores >= cut), -abs(cut - np.median(scores))))
    return float(target)


def balanced(y, pred):
    return float((pred[y].mean() + (~pred[~y]).mean()) / 2)


def calibrated(y, score):
    """Fit a sigmoid on grouped development predictions."""
    center, spread = score.mean(), max(score.std(), 1e-6)
    x = np.column_stack([(score - center) / spread, np.ones(len(score))])
    coef = np.zeros(2)
    for _ in range(20):
        prob = 1 / (1 + np.exp(-np.clip(x @ coef, -30, 30)))
        err = x.T @ (prob - y) + .25 * coef
        hessian = x.T @ (x * (prob * (1 - prob))[:, None]) + .25 * np.eye(2)
        step = np.linalg.solve(hessian, err)
        coef -= step
        if np.linalg.norm(step) < 1e-8:
            break
    return float(coef[0] / spread), float(coef[1] - coef[0] * center / spread)


def probability(score, calibrator):
    weight, bias = calibrator
    return 1 / (1 + np.exp(-np.clip(weight * score + bias, -30, 30)))


def folds(groups):
    names = sorted(set(groups))
    np.random.default_rng(SPLIT_SEED).shuffle(names)
    for test_group in np.array_split(names, 4):
        test = np.isin(groups, test_group)
        yield ~test, test


def shuffled(y, groups, seed):
    """Rotate whole label sequences between templates, aligning relative position."""
    rng = np.random.default_rng(seed)
    group_names = sorted(set(groups))
    if len(group_names) < 2:
        return np.roll(y, 1)
    rng.shuffle(group_names)
    permuted = y.copy()
    for dst, src in zip(group_names, group_names[1:] + group_names[:1]):
        ix = np.flatnonzero(groups == dst)
        old = y[groups == src]
        positions = (np.arange(len(ix)) * len(old) // len(ix)).astype(int)
        permuted[ix] = old[positions]
    return permuted


def oof_visible(x, y, groups):
    scores = np.empty(len(y))
    for train, test in folds(groups):
        scores[test] = predict(x[test], ridge(x[train], y[train]))
    return scores


def oof_states(x, y, groups, null=False):
    scores = np.empty(len(y))
    for i, (train, test) in enumerate(folds(groups)):
        fitting = shuffled(y[train], groups[train], 883 + i) if null else y[train]
        scores[test] = predict(x[test], direction(x[train], fitting))
    return scores


def grouped_intervals(y, predictions, groups):
    keys = sorted(set(groups))
    confusion = np.asarray([
        [[np.sum((groups == group) & y & pred), np.sum((groups == group) & y),
          np.sum((groups == group) & ~y & ~pred), np.sum((groups == group) & ~y)] for group in keys]
        for pred in predictions
    ])
    rng = np.random.default_rng(SPLIT_SEED)
    boot = rng.integers(len(keys), size=(BOOT, len(keys)))
    t = confusion[:, boot, :].sum(axis=2)
    good = (t[0, :, 1] > 0) & (t[0, :, 3] > 0)
    if not good.any():
        return {}, 0
    v = (t[:, good, 0] / t[:, good, 1] + t[:, good, 2] / t[:, good, 3]) / 2
    interval = lambda x: np.quantile(x, [.025, .975]).round(6).tolist()
    result = {name: interval(scores) for name, scores in zip(('visible', 'logits', 'probe', 'shuffled'), v)}
    result['probe_minus_visible'] = interval(v[2] - v[0])
    result['probe_minus_logits'] = interval(v[2] - v[1])
    result['probe_minus_shuffled'] = interval(v[2] - v[3])
    return result, int(good.sum())


def metrics(y, scores, cut, calibrator):
    pred = scores >= cut
    p = probability(scores, calibrator)
    tp = int(np.sum(pred & y))
    fp = int(np.sum(pred & ~y))
    confidence = (p >= .8) | (p <= .2)
    sign = p >= .5
    pos_mean, neg_mean = scores[y].mean(), scores[~y].mean()
    pos_std, neg_std = scores[y].std(), scores[~y].std()
    spread = np.sqrt((pos_std ** 2 + neg_std ** 2) / 2)
    bins = np.minimum(4, (p * 5).astype(int))
    ece = sum(abs((p[bins == k] - y[bins == k]).sum()) for k in range(5)) / len(y)
    return dict(balanced_accuracy=balanced(y, pred), precision=tp / (tp + fp) if tp + fp else None,
                recall=tp / int(y.sum()), specificity=float((~pred[~y]).mean()),
                brier=float(np.mean((p - y) ** 2)), calibration_error=float(ece),
                trigger_coverage=float(pred.mean()),
                confidence_coverage=float(confidence.mean()),
                confidence_risk=float((sign[confidence] != y[confidence]).mean()) if confidence.any() else None,
                positive_mean=float(pos_mean), negative_mean=float(neg_mean),
                positive_std=float(pos_std), negative_std=float(neg_std),
                effect_size=float((pos_mean - neg_mean) / spread) if spread else None,
                threshold=cut), pred, p


def operating_intervals(y, predictions, groups):
    keys = sorted(set(groups))
    rng = np.random.default_rng(SPLIT_SEED)
    boot = rng.integers(len(keys), size=(BOOT, len(keys)))
    result = {}
    for name, (pred, prob) in zip(('visible', 'logits', 'probe', 'shuffled'), predictions):
        conf = (prob >= .8) | (prob <= .2)
        outcomes = np.column_stack((pred & y, pred, y, (prob - y) ** 2, np.ones(len(y)),
                                    conf, conf & ((prob >= .5) != y)))
        totals = np.asarray([outcomes[groups == key].sum(axis=0) for key in keys])
        t = totals[boot].sum(axis=1)
        columns = dict(precision=(0, 1), recall=(0, 2), brier=(3, 4), trigger_coverage=(1, 4),
                       confidence_coverage=(5, 4), confidence_risk=(6, 5))
        result[name] = {k: np.quantile(t[t[:, b] > 0, a] / t[t[:, b] > 0, b], [.025, .975]).tolist()
                        for k, (a, b) in columns.items() if np.any(t[:, b] > 0)}
    return result


def sample(e, score, correct):
    return {k: e.get(k) for k in ('run', 'episode', 'template', 'split', 'turn', 'offset', 'prefix_tokens',
                                   'sha256', 'state_byte_offset', 'lead_tokens', 'lead_ms_estimate', 'lead_ms_sage')} | dict(
        observed=e['labels']['observed'], admissible=e['labels']['admissible'], score=float(score),
        actual=bool(correct))


def evaluate(entries, vectors, blocks):
    for point in POINTS:
        for target in TARGETS:
            rows = [(j, e, label(e, target)) for j, e in enumerate(entries)
                    if point in e['points'] and e['split'] in ('main', 'heldout') and label(e, target) is not None
                    and not (point == 'post_tool' and e['visible'].get('correction_after_observation'))]
            n_train = sum(e['split'] == 'main' for _, e, _ in rows)
            if not rows or n_train == 0 or n_train == len(rows):
                continue
            ix, es, values = zip(*rows)
            y = np.asarray(values, dtype=bool)
            groups = np.asarray([e['template'] for e in es])
            train = np.asarray([e['split'] == 'main' for e in es])
            test = ~train
            yt, yh, gt, gh = y[train], y[test], groups[train], groups[test]
            if min(yt.sum(), (~yt).sum(), yh.sum(), (~yh).sum()) < 2 or len(set(gt)) < 4 or len(set(gh)) < 2:
                continue
            x = tuple(np.asarray(seq) for seq in zip(*map(features, es)))
            baseline = [oof_visible(a[train], yt, gt) for a in x]
            candidates = [threshold(yt, scores) for scores in baseline]
            best = max(range(2), key=lambda j: balanced(yt, baseline[j] >= candidates[j]))
            logit_choice = max((2, 3), key=lambda j: balanced(yt, baseline[j] >= candidates[j]))
            base_model = ridge(x[best][train], yt)
            logit_model = ridge(x[logit_choice][train], yt)
            base_test = predict(x[best][test], base_model)
            logit_test = predict(x[logit_choice][test], logit_model)
            base_m, base_p, base_prob = metrics(yh, base_test, candidates[best], calibrated(yt, baseline[best]))
            log_m, log_p, log_prob = metrics(yh, logit_test, candidates[logit_choice],
                                             calibrated(yt, baseline[logit_choice]))
            for k, block in enumerate(blocks):
                states = vectors[list(ix), k]
                state_oof = oof_states(states[train], yt, gt)
                null_oof = oof_states(states[train], yt, gt, null=True)
                real_dir = direction(states[train], yt)
                null_dir = direction(states[train], shuffled(yt, gt, 883))
                scores = []
                models = []
                cuts = []
                calibrators = []
                dev_scores = []
                for axis, train_oof in ((real_dir, state_oof), (null_dir, null_oof)):
                    train_pair = np.column_stack((baseline[logit_choice], train_oof))
                    blend = ridge(train_pair, yt, penalty=2.0)
                    test_pair = np.column_stack((logit_test, predict(states[test], axis)))
                    pred = predict(test_pair, blend)
                    fit = predict(train_pair, blend)
                    scores.append(pred)
                    models.append(blend)
                    cuts.append(threshold(yt, fit))
                    calibrators.append(calibrated(yt, fit))
                    dev_scores.append(balanced(yt, fit >= cuts[-1]))
                probe_m, probe_p, probe_prob = metrics(yh, scores[0], cuts[0], calibrators[0])
                null_m, null_p, null_prob = metrics(yh, scores[1], cuts[1], calibrators[1])
                intervals, draws = grouped_intervals(yh, (base_p, log_p, probe_p, null_p), gh)
                operating = operating_intervals(yh, ((base_p, base_prob), (log_p, log_prob),
                                                      (probe_p, probe_prob), (null_p, null_prob)), gh)
                selected = np.flatnonzero(real_dir[0]).tolist()
                eh = np.asarray(es, dtype=object)[test]
                evidence = []
                for category, mask in (('hit', probe_p & yh), ('false_trigger', probe_p & ~yh),
                                       ('miss', ~probe_p & yh)):
                    if mask.any():
                        eligible = np.flatnonzero(mask)
                        chosen = eligible[np.argmax(scores[0][eligible])] if category != 'miss' else eligible[np.argmin(scores[0][eligible])]
                        evidence.append(dict(category=category, **sample(eh[chosen], scores[0][chosen], yh[chosen])))
                lead = [e['lead_tokens'] for e, p, v in zip(eh, probe_p, yh) if p and v and e['lead_tokens'] is not None]
                lead_ms = [e['lead_ms_estimate'] for e, p, v in zip(eh, probe_p, yh)
                           if p and v and e['lead_ms_estimate'] is not None]
                lead_sage = [e['lead_ms_sage'] for e, p, v in zip(eh, probe_p, yh)
                             if p and v and e.get('lead_ms_sage') is not None]
                yield dict(schema=1, model_sha=MODEL_SHA, quantization='Q2_0',
                           actor_revision='9d50d17f7', sage_revision='a5c906e234dd896beff7882dd406ca8f42b6b5a9',
                           point=point, target=target, block=block, tensor=f'l_out-{block}',
                           heldout_rows=int(test.sum()), positives=int(yh.sum()), prevalence=float(yh.mean()),
                           heldout_templates=len(set(gh)), train_rows=int(train.sum()),
                           train_templates=len(set(gt)),
                           causal_visible=('counts', 'counts + words')[best],
                           causal_logit=('counts + logits', 'counts + words + logits')[logit_choice - 2],
                           development=dict(logit_balanced_accuracy=balanced(yt, baseline[logit_choice] >= candidates[logit_choice]),
                                            probe_balanced_accuracy=dev_scores[0]),
                           visible=base_m, logits=log_m, probe=probe_m, shuffled=null_m,
                           intervals=intervals, operating_intervals=operating, bootstrap_draws=draws,
                           lead_tokens_median=statistics.median(lead) if lead else None,
                           lead_ms_estimate_median=statistics.median(lead_ms) if lead_ms else None,
                           lead_ms_sage_median=statistics.median(lead_sage) if lead_sage else None,
                           evidence=evidence,
                           direction=dict(indices=selected, weights=real_dir[0][selected].tolist(),
                                          bias=real_dir[1], normalization='training score standard deviation',
                                          combination=dict(weights=models[0][0].tolist(), bias=models[0][1]),
                                          calibration=dict(weight=calibrators[0][0], bias=calibrators[0][1])))


def export(output, results, parity_report):
    readouts = output / 'readouts'
    readouts.mkdir(exist_ok=True)
    records = {}
    with (output / 'atlas.jsonl').open('x') as js, (output / 'atlas.csv').open('x') as fh:
        columns = ('point', 'target', 'block', 'heldout_rows', 'positives', 'prevalence', 'causal_visible',
                   'visible_balanced_accuracy', 'logits_balanced_accuracy', 'probe_balanced_accuracy',
                   'shuffled_balanced_accuracy', 'intervals', 'precision', 'recall', 'specificity',
                   'positive_mean', 'negative_mean', 'positive_std', 'negative_std', 'effect_size',
                   'brier', 'calibration_error', 'operating_intervals', 'trigger_coverage',
                   'confidence_coverage', 'confidence_risk', 'lead_tokens_median',
                   'lead_ms_estimate_median', 'lead_ms_sage_median', 'evidence')
        csv_file = csv.DictWriter(fh, columns)
        csv_file.writeheader()
        for record in results:
            js.write(json.dumps(record) + '\n')
            csv_row = {k: record[k] for k in columns if k in record}
            for model in ('visible', 'logits', 'probe', 'shuffled'):
                csv_row[model + '_balanced_accuracy'] = record[model]['balanced_accuracy']
            csv_row.update({k: record['probe'][k] for k in columns if k in record['probe']})
            csv_row.update(intervals=json.dumps(record['intervals']),
                           operating_intervals=json.dumps(record['operating_intervals']),
                           evidence=json.dumps(record['evidence']))
            csv_file.writerow(csv_row)
            if record['point'] in POINTS[:5]:
                key = f"{record['target']}.block{record['block']}"
                weights = np.zeros(4096)
                direction = record['direction']
                weights[direction['indices']] = direction['weights']
                records.setdefault(record['point'], {})[key] = dict(block=record['block'],
                                                                     bias=direction['bias'],
                                                                     weights=weights.tolist())
    for point, directions in records.items():
        items = list(directions.items())
        for i in range(0, len(items), 32):
            with (readouts / f'{point}-{i // 32 + 1}.json').open('x') as fh:
                json.dump(dict(items[i:i + 32]), fh, separators=(',', ':'))
                fh.write('\n')
    (output / 'parity.json').write_text(json.dumps(parity_report, indent=2) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('capture', type=Path)
    ap.add_argument('output', type=Path)
    ap.add_argument('--blocks', default=','.join(map(str, BLOCKS)))
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    blocks = tuple(map(int, args.blocks.split(',')))
    entries, vectors = load(args.capture, blocks)
    report = parity(entries)
    export(args.output, evaluate(entries, vectors, blocks), report)
    print(json.dumps(dict(checkpoints=len(entries), parity=report)))


if __name__ == '__main__':
    main()
