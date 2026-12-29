"""Descriptive held-out balanced accuracy, with a training-label permutation."""
from array import array
import json
import random
import sys


def split(rows):
    tasks = [r['task'] for r in rows]
    if len(set(tasks)) != len(tasks):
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


def score(xs, labels, test, truth):
    means = []
    for y in (0, 1):
        group = [x for x, label in zip(xs, labels) if label == y]
        means.append([sum(col)/len(group) for col in zip(*group)])
    direction = [b-a for a, b in zip(*means)]
    offset = sum((a+b)*w/2 for a, b, w in zip(*means, direction))
    pred = [sum(a*b for a, b in zip(x, direction)) > offset for x in test]
    return sum(sum(p == y for p, t in zip(pred, truth) if t == y)/truth.count(y)
               for y in (0, 1))/2


def features(hooks):
    for k, v in hooks.items():
        if k.startswith('kqv_out-'):
            for h in range(32):
                yield f'{k}/head{h}', array('f', v[h*128:(h+1)*128])
        else:
            yield k, array('f', v)


def load(src):
    header = json.loads(next(src))
    rows = []
    for _ in range(header['count']):
        r = json.loads(next(src))
        if r['mode'] != header['mode']:
            raise ValueError('mixed experiments')
        r['hooks'] = dict(features(r['hooks']))
        rows.append(r)
    if json.loads(next(src)) != {'complete': len(rows)} or src.read():
        raise ValueError('invalid capture')
    return rows


def permute(labels):
    if len(set(labels)) < 2:
        raise ValueError('cannot shuffle a single class')
    rng = random.Random(17)
    shuffled = labels.copy()
    while shuffled == labels:
        rng.shuffle(shuffled)
    return shuffled


def main(rows):
    train, test = split(rows)
    labels = [r['label'] for r in train]
    truth = [r['label'] for r in test]
    shuffled = permute(labels)
    print(json.dumps({'train': len(train), 'train_positive': sum(labels),
                      'test_positive': sum(truth), 'test': [r['task'] for r in test]}))
    for k in train[0]['hooks']:
        xs = [r['hooks'][k] for r in train]
        held = [r['hooks'][k] for r in test]
        print(json.dumps(dict(hook=k, balanced=score(xs, labels, held, truth),
                              shuffled=score(xs, shuffled, held, truth))))


if __name__ == '__main__':
    with open(sys.argv[1]) as f:
        main(load(f))
