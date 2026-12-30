"""Match Sage residuals to read-only points from the actor's Prism library."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

import numpy as np

from fit import load
from replay import BLOCKS, DENSE, checkpoints, digest, inputs
from verify import SCAN, by_id

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tool-activations' / 'bonsai'))
from states import Reader

SITES = (*(f'l_out-{b}' for b in BLOCKS), 'attn_output-15', 'linear_attn_out-20', 'ffn_out-20')


def plan(actor, root):
    root.mkdir(parents=True, exist_ok=False)
    count = 0
    with (root / 'input.bin').open('xb') as payload, (root / 'index.jsonl').open('x') as index:
        for row, journal in inputs([actor]):
            if row['case'] not in DENSE or row['seed'] != 101:
                continue
            run = f"{row['case']}-{row['seed']}"
            for turn in row['turns'][:2]:
                pref = turn['prompt_ids']
                seq = pref + turn['output_ids']
                token_info = turn['response']['choices'][0]['logprobs']['content']
                offsets, _ = checkpoints(token_info, True)
                marks = sorted(len(pref) + off for off in offsets)
                items = [len(seq), *seq, len(marks), *marks]
                payload.write(struct.pack(f'<{len(items)}I', *items))
                for n in marks:
                    check = dict(run=run, turn=turn['number'], prefix_tokens=n, sha256=digest(seq[:n]),
                                 last=seq[n - 1], episode=journal.name, points=offsets[n - len(pref)])
                    index.write(json.dumps(check) + '\n')
                    count += 1
    print(json.dumps(dict(points=count, sites=SITES)))


def compare(root, sage):
    entries, vectors = load(sage, SCAN)
    keys = by_id(entries)
    reader = Reader(root / 'capture.bin')
    counts = Counter()
    cosine = []
    relative = []
    vs_actor = []
    with reader.f, (root / 'index.jsonl').open() as index:
        for ix, point in zip(index, reader.captured(), strict=True):
            row = json.loads(ix)
            key = (row['run'], row['turn'], row['prefix_tokens'], row['sha256'])
            j = keys[key]
            if (point['tokens'], point['last']) != (row['prefix_tokens'], row['last']):
                raise ValueError(f'misaligned Prism point at {key}')
            counts.update(point['hooks'].keys())
            for block in BLOCKS:
                a = point['hooks'][f'l_out-{block}'].astype('float64')
                b = vectors[j, SCAN.index(block)].astype('float64')
                a_norm, b_norm = np.linalg.norm(a), np.linalg.norm(b)
                cosine.append(float(a @ b / (a_norm * b_norm)))
                relative.append(float(np.linalg.norm(a - b) / a_norm))
            tri = dict(prism=point['top'][0][0], sage=entries[j]['diagnostic']['top'])
            actor = entries[j].get('actor') or []
            if actor:
                tri['actor'] = actor[0]['id']
            vs_actor.append(tri)
    result = dict(points=len(vs_actor), sites=dict(counts), shared_rows=len(cosine),
                  min_cosine=min(cosine), median_cosine=float(np.median(cosine)),
                  median_relative_l2=float(np.median(relative)), max_relative_l2=max(relative),
                  prism_sage_argmax=sum(x['prism'] == x['sage'] for x in vs_actor),
                  actor_rows=sum('actor' in x for x in vs_actor),
                  prism_actor_argmax=sum(x['prism'] == x.get('actor') for x in vs_actor))
    print(json.dumps(result, indent=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=('plan', 'compare'))
    ap.add_argument('first', type=Path)
    ap.add_argument('second', type=Path)
    args = ap.parse_args()
    if args.mode == 'plan':
        plan(args.first, args.second)
    else:
        compare(args.first, args.second)


if __name__ == '__main__':
    main()
