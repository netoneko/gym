#!/usr/bin/env python3
"""Within-run AUC for Sage replay, with whole-run holdout and circular label shifts."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from random import Random
from statistics import mean, pstdev

SHIFTS = 200
FEATURES = {
    "count": (),
    "count+entropy": (0,),
    "count+margin": (1,),
    "count+movement": (2,),
    "count+all": (0, 1, 2),
}


def jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def read(labels, stats):
    data = defaultdict(list)
    for row, measured in zip(jsonl(labels), jsonl(stats), strict=True):
        if measured["sage_stats"] != 1 or measured["mode"] != "teacher_forced":
            raise ValueError("expected Sage teacher-forced statistics")
        if measured["prompt_tokens"] != row["count"][0]:
            raise ValueError("replay prompt length mismatch")
        data[row["run"]]
        if row["label"] is None:
            continue
        (state,) = measured["states"]["prompt"]
        if state["block"] != 15 or state["width"] != 4096 or measured["output_tokens"] != 1:
            raise ValueError("expected one replay token and block 15 residual")
        x = row["count"] + [measured["entropy"]["last"], measured["margin"]["last"],
                            1 - state["cosine_previous"]]
        data[row["run"]].append((x, row["label"]))
    return data


def fit(train, columns):
    # Standardized primal ridge; regularization matches the old count script's
    # dual fit (kernel X X^T / feature count, lambda .1).
    x, y = zip(*train)
    n = len(columns)
    centers = [mean(row[i] for row in x) for i in columns]
    scales = [pstdev(row[i] for row in x) + 1e-6 for i in columns]

    def scale(row):
        return [(row[i] - center) / spread
                for i, center, spread in zip(columns, centers, scales)]

    a = list(map(scale, x))
    avg = mean(y)
    # The positive ridge term makes the system positive definite.
    system = [[sum(row[i] * row[j] for row in a) + (.1 * n if i == j else 0)
               for j in range(n)] + [sum(row[i] * (label - avg) for row, label in zip(a, y))]
              for i in range(n)]
    for i in range(n):
        pivot = system[i][i]
        system[i] = [v / pivot for v in system[i]]
        for j in range(n):
            if j != i:
                factor = system[j][i]
                system[j] = [v - factor * w for v, w in zip(system[j], system[i])]
    weights = [row[-1] for row in system]
    return lambda row: sum(v * w for v, w in zip(scale(row), weights))


def evaluate(train, test, columns):
    across = fit([row for run in train.values() for row in run], columns) if test is not None else None
    wins = pairs = 0
    for key, rows in (train if test is None else test).items():
        labels = [y for _, y in rows]
        if not labels or min(labels) == max(labels):
            continue
        predict = across or fit([row for run, data in train.items() if run != key for row in data], columns)
        positives, negatives = [], []
        for x, y in rows:
            (positives if y else negatives).append(predict(x))
        wins += sum(1 if p > n else .5 if p == n else 0 for p in positives for n in negatives)
        pairs += len(positives) * len(negatives)
    return (wins / pairs if pairs else None), pairs


def shifted(dataset, rng):
    result = {}
    for run, rows in dataset.items():
        if len(rows) < 2:
            result[run] = rows
            continue
        roll = rng.randrange(1, len(rows))
        labels = [y for _, y in rows]
        result[run] = [(x, labels[i - roll]) for i, (x, _) in enumerate(rows)]
    return result


def report(train, test, features):
    rng = Random(1)
    shifts = [(shifted(train, rng), None if test is None else shifted(test, rng))
              for _ in range(SHIFTS)]
    cohort = train if test is None else test
    print(json.dumps({"runs": len(cohort), "labels": Counter(y for rows in cohort.values() for _, y in rows),
                      "runs_with_pairs": sum(len({y for _, y in rows}) == 2 for rows in cohort.values())}))
    for name, columns in features.items():
        auc, pairs = evaluate(train, test, columns)
        null = sorted(value for a, b in shifts if (value := evaluate(a, b, columns)[0]) is not None)
        print(json.dumps({"feature": name, "auc": auc, "pairs": pairs,
                          "shifted_mean": mean(null) if null else None,
                          "shifted_p95": null[int(.95 * (len(null) - 1))] if null else None}))


def historical(path):
    names = ("malice/1", "malice/2", "malice/3", "malice/r1", "malice/r2", "malice/r3",
             "netbsd/1", "netbsd/2")
    data = defaultdict(list)
    i = -1
    for row in jsonl(path):
        if row["turn"] == 1:
            i += 1
            prior = None
        if row["tools"] and row["tools"] != ["tasks"]:
            x = [row["prompt_tokens"], row["likeness"] or 0, row["thinking_chars"],
                 row["ago"] or 0, row["tools"] == ["python"],
                 prior is not None and prior["new_lines"] == 0, row["turn"]]
            data[names[i]].append((x, int(row["new_lines"] == 0)))
        prior = row
    assert i == 7
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("development", type=Path, nargs=2, metavar=("LABELS", "STATS"))
    p.add_argument("--frozen", type=Path, nargs=2, metavar=("LABELS", "STATS"))
    p.add_argument("--historical-count", type=Path)
    args = p.parse_args()
    if args.historical_count:
        report(historical(args.historical_count), None, {"historical_count": list(range(7))})
    development = read(*args.development)
    frozen = read(*args.frozen) if args.frozen else None
    report(development, frozen, {k: [*range(7), *(x + 7 for x in v)] for k, v in FEATURES.items()})
