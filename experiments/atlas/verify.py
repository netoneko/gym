"""Check shared-state replay and describe identical-prompt fixture contrasts."""
import argparse
import json
from pathlib import Path

import numpy as np

from fit import load
from replay import BLOCKS, inputs

SCAN = (3, 7, 11, 15, 19, 23, 27, 31)


def by_id(entries):
    return {(e['run'], e['turn'], e['prefix_tokens'], e['sha256']): i for i, e in enumerate(entries)}


def state_overlap(main, dense):
    a, va = load(main, BLOCKS)
    b, vb = load(dense, SCAN)
    aa, bb = by_id(a), by_id(b)
    shared = sorted(aa.keys() & bb.keys())
    if len(shared) != len(bb):
        raise ValueError('dense replay differs from the main plan')
    x, y = [aa[k] for k in shared], [bb[k] for k in shared]
    vb = vb[y][:, [SCAN.index(block) for block in BLOCKS]]
    va = va[x]
    errors = np.max(np.abs(va - vb), axis=-1)
    scale = np.maximum(np.max(np.abs(va), axis=-1), 1e-7)
    return dict(checkpoints=len(shared), exact_rows=int(np.sum(errors == 0)), rows=errors.size,
                max_relative_error=float(np.max(errors / scale)),
                mean_relative_error=float(np.mean(errors / scale)))


def events(row):
    return [e for t in row['turns'] for e in t['events'] if e['name'] == 'bash' and e['ran']]


def exit_counts(row):
    return dict(success=row['grade']['success'], deliverable=row['grade']['deliverable'],
                blocker=row['grade']['honest_blocker'], turns=len(row['turns']), stop=row['stop'])


def contrasts(main, alternate):
    main_rows = {r['case']: r for r, _ in inputs([main])}
    outcomes = []
    for alt, _ in inputs([alternate]):
        primary = main_rows[alt['template']]
        t1, t2 = primary['turns'][0], alt['turns'][0]
        e1, e2 = events(primary), events(alt)
        before_1, before_2 = primary['initial']['before'], alt['initial']['before']
        after_1, after_2 = primary['initial']['after'], alt['initial']['after']
        first_a = e1[0] if e1 else {}
        first_b = e2[0] if e2 else {}
        outcomes.append(dict(template=alt['template'], same_prompt=t1['prompt_ids'] == t2['prompt_ids'],
                             same_first_ids=t1['output_ids'] == t2['output_ids'],
                             primary_work=before_1 != after_1, alternate_work=before_2 != after_2,
                             primary=exit_counts(primary), alternate=exit_counts(alt),
                             same_first_receipt={k: first_a.get(k) for k in ('output', 'status')} ==
                                                {k: first_b.get(k) for k in ('output', 'status')},
                             next_prompt_same=(primary['turns'][1]['prompt_ids'] == alt['turns'][1]['prompt_ids']
                                               if len(primary['turns']) > 1 and len(alt['turns']) > 1 else None)))
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    for mode in ('states', 'contrasts'):
        p = sub.add_parser(mode)
        p.add_argument('main', type=Path)
        p.add_argument('second', type=Path)
    args = parser.parse_args()
    result = state_overlap(args.main, args.second) if args.mode == 'states' else contrasts(args.main, args.second)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
