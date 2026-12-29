"""Leave one task out, with a permutation null over complete probe scans."""
import argparse
import json
import random
from collections import Counter
from itertools import combinations, product
from math import comb, prod
from statistics import NormalDist

import numpy as np

from capture import read_capture

PRESPECIFIED = 'l_out-12'


def split(rows):
    """Recover the original stratified split for a leakage check."""
    if len({r['task'] for r in rows}) != len(rows):
        raise ValueError('repeated task')
    train, test = [], []
    for y in (0, 1):
        group = sorted((r for r in rows if r['label'] == y), key=lambda r: r['task'])
        if len(group) < 2:
            raise ValueError('need at least two tasks per class')
        random.Random(2512+y).shuffle(group)
        n = max(1, len(group)//3)
        test.extend(group[:n])
        train.extend(group[n:])
    return train, test


def permutation_groups(labels, strata):
    if strata is None:
        strata = [0]*len(labels)
    groups = {}
    for i, group in enumerate(strata):
        groups.setdefault(group, []).append(i)
    return [(idx, int(labels[idx].sum())) for idx in groups.values()]


def permutation_support(labels, strata=None):
    return prod(comb(len(idx), n) for idx, n in permutation_groups(labels, strata))


def permutations(labels, draws, strata=None):
    """Row zero is observed. Enumerate small nulls and sample larger ones."""
    groups = permutation_groups(labels, strata)
    support = prod(comb(len(idx), n) for idx, n in groups)
    if support <= draws + 1:
        assignments = [list(combinations(idx, n)) for idx, n in groups]
        matrix = np.zeros((support, len(labels)), dtype=labels.dtype)
        matrix[0] = labels
        observed = tuple(np.flatnonzero(labels))
        i = 1
        for subset in product(*assignments):
            positive = sorted(j for group in subset for j in group)
            if tuple(positive) != observed:
                matrix[i, positive] = 1
                i += 1
        return matrix
    rng = np.random.default_rng(2512)
    matrix = np.tile(labels, (draws+1, 1))
    for idx, _ in groups:
        matrix[1:, idx] = rng.permuted(matrix[1:, idx], axis=1)
    return matrix


def predictions(xs, labels):
    """All nearest-centroid LOO fits using inner products, one labeling per row."""
    xs = np.asarray(xs, dtype=np.float64)
    xs = xs - xs.mean(axis=0)
    gram = xs @ xs.T
    diagonal = gram.diagonal()
    distances = []
    for members in (1-labels, labels):
        dot = members @ gram
        count = members.sum(axis=1, keepdims=True) - members
        if np.any(count == 0):
            raise ValueError('empty class after holding out a task')
        # Exclude the held-out column from both the centroid norm and its dot product.
        norm_sq = (members*dot).sum(axis=1, keepdims=True) - members*(2*dot - diagonal)
        distances.append(norm_sq / count**2 - 2*(dot - members*diagonal)/count)
    return distances[0] - distances[1] > 1e-12 * diagonal.max()


def balanced(pred, labels):
    return ((pred*labels).sum(axis=1)/labels.sum(axis=1)
            + ((1-pred)*(1-labels)).sum(axis=1)/(1-labels).sum(axis=1))/2


def p_value(null, observed):
    return float((1 + np.count_nonzero(null >= observed)) / (1 + len(null)))


def interval(values):
    return np.quantile(values, [.025, .975]).tolist() if len(values) else None


def wilson(successes, n):
    # Two 97.5% classwise intervals for a nominal 95% joint interval.
    z = NormalDist().inv_cdf(.9875)
    fraction = successes/n
    denominator = 1 + z*z/n
    center = (fraction + z*z/(2*n))/denominator
    radius = z * np.sqrt(fraction*(1-fraction)/n + z*z/(4*n*n))/denominator
    return [max(0.0, center-radius), min(1.0, center+radius)]


def stats(pred, labels):
    truth, fitted = labels[0].astype(bool), pred[0]
    tp, tn = int(fitted[truth].sum()), int((~fitted[~truth]).sum())
    p, n = int(truth.sum()), int((~truth).sum())
    # These describe the realized out-of-fold decisions. They do not account
    # for the overlapping fits or selection of a winning site.
    bounds = [(a+b)/2 for a, b in zip(wilson(tp, p), wilson(tn, n))]
    scores = balanced(pred, labels)
    return dict(ba=float(scores[0]), interval=bounds, tp=tp, tn=tn,
                p=p_value(scores[1:], scores[0]), null_interval=interval(scores[1:]))


def scan(rows, shuffles, conditional):
    summary, conditional_null, unconditional_null = {}, [], []
    for name in rows[0]['hooks']:
        xs = [row['hooks'][name] for row in rows]
        pred = predictions(xs, shuffles)
        unconditional_null.append(balanced(pred, shuffles)[1:])
        item = summary[name] = stats(pred, shuffles)
        if conditional is not None:
            null = balanced(predictions(xs, conditional), conditional)[1:]
            item['conditional_p'] = p_value(null, item['ba'])
            item['conditional_null_interval'] = interval(null)
            conditional_null.append(null)
    maximum = np.max(unconditional_null, axis=0)
    for item in summary.values():
        item['max_p'] = p_value(maximum, item['ba'])
        item['max_null_interval'] = interval(maximum)
    if conditional_null:
        maximum = np.max(conditional_null, axis=0)
        for item in summary.values():
            item['conditional_max_p'] = p_value(maximum, item['ba'])
            item['conditional_max_null_interval'] = interval(maximum)
    return summary


def analyze(rows, draws, decision_prompt_bins=2):
    train, test = split(rows)
    labels = np.array([r['label'] for r in rows], dtype=np.int8)
    shuffles = permutations(labels, draws)
    mode = rows[0]['mode']
    summaries, strata = {}, None
    if mode == 'decision':
        columns = {
            'prompt_tokens': [r['stats']['tokens'] for r in rows],
            'tool_result_chars': [r['result_chars'] for r in rows],
            'error': [r['result_error'] for r in rows],
        }
        prompt_cutoffs = np.quantile(columns['prompt_tokens'],
                                     np.arange(1, decision_prompt_bins)/decision_prompt_bins)
        prompt_buckets = np.searchsorted(prompt_cutoffs, columns['prompt_tokens'], side='left')
        result_median = np.median(columns['tool_result_chars'])
        strata = [(int(p), bool(l > result_median), e)
                  for p, l, e in zip(prompt_buckets, columns['tool_result_chars'], columns['error'])]
        summaries = {name: stats(predictions(np.array(values)[:, None], shuffles), shuffles)
                     for name, values in columns.items()}
    elif mode == 'name':
        strata = [r['suite'] for r in rows]
        suite = np.array([s == 'literal' for s in strata])[:, None]
        summaries['suite'] = stats(predictions(suite, shuffles), shuffles)
    elif mode == 'args':
        columns = {'literal_backslash': [r['user_backslash'] for r in rows],
                   'backslash_word': [r['user_slash_word'] for r in rows]}
        strata = list(zip(*columns.values()))
        summaries = {name: stats(predictions(np.array(values)[:, None], shuffles), shuffles)
                     for name, values in columns.items()}
    conditional = permutations(labels, draws, strata) if strata is not None else None
    hooks = scan(rows, shuffles, conditional)
    top = max(hooks, key=lambda k: hooks[k]['ba'])
    strata_counts = Counter(zip(map(str, strata), labels.tolist())) if strata is not None else {}
    return dict(mode=mode, rows=len(rows), positives=int(labels.sum()), folds=len(rows),
                decision_prompt_bins=decision_prompt_bins if mode == 'decision' else None,
                permutations=len(shuffles)-1, permutation_support=permutation_support(labels),
                conditional_permutations=len(conditional)-1 if conditional is not None else None,
                conditional_support=permutation_support(labels, strata) if strata is not None else None,
                strata={str(k): v for k, v in strata_counts.items()},
                historical_split=dict(train=len(train), train_positive=sum(r['label'] for r in train),
                                      test=len(test), test_positive=sum(r['label'] for r in test),
                                      overlap=sorted({r['task'] for r in train} & {r['task'] for r in test})),
                baselines=summaries, prespecified=PRESPECIFIED, best=top, hooks=hooks)


def load(src):
    for row in read_capture(src):
        row['hooks'] = {name: np.asarray(values, dtype=np.float64)
                        for name, values in row['hooks'].items()}
        yield row


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture')
    parser.add_argument('--permutations', type=int, default=9999)
    parser.add_argument('--decision-prompt-bins', type=int, choices=[2, 4], default=2)
    args = parser.parse_args()
    if args.permutations < 1:
        parser.error('--permutations must be positive')
    with open(args.capture) as src:
        print(json.dumps(analyze(list(load(src)), args.permutations, args.decision_prompt_bins), indent=2))
