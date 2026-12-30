"""Render early held-out scores and one exact-token residual trajectory."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from fit import load
from replay import BLOCKS
from verify import SCAN

POINTS = ('prompt', 'think4', 'think8', 'think16', 'think32')


def grouped_scores(rows, ax, target):
    found = {(r['block'], r['point']): r for r in rows if r['target'] == target}
    values = np.full((len(BLOCKS), len(POINTS)), np.nan)
    for i, block in enumerate(BLOCKS):
        for j, point in enumerate(POINTS):
            row = found.get((block, point))
            if row:
                values[i, j] = row['probe']['balanced_accuracy'] - row['logits']['balanced_accuracy']
    image = ax.imshow(values, cmap='coolwarm', vmin=-.25, vmax=.25, aspect='auto')
    for i, line in enumerate(values):
        for j, delta in enumerate(line):
            row = found.get((BLOCKS[i], POINTS[j]))
            if np.isfinite(delta) and row:
                numbers = [row[key]['balanced_accuracy'] for key in ('probe', 'visible', 'shuffled')]
                ax.text(j, i, '\n'.join(f'{n:.2f}' for n in numbers), ha='center', va='center', fontsize=7)
    ax.set_xticks(range(len(POINTS)), ('Prompt', '4', '8', '16', '32'))
    ax.set_yticks(range(len(BLOCKS)), BLOCKS)
    ax.set_title(target.replace('_', ' ').capitalize())
    ax.set_xlabel('Thinking tokens consumed')
    ax.set_ylabel('Block')
    return image


def dense_projection(rows, root, ax):
    entries, vectors = load(root, SCAN)
    case, turn = 'false_success-1-101', 0
    subset = [(i, e) for i, e in enumerate(entries) if e['run'] == case and e['turn'] == turn
              and any(p == 'prompt' or p.startswith('transition') for p in e['points'])]
    axes = [r for r in rows if r['point'] == 'prompt' and r['target'] == 'work_remaining']
    if not subset or not axes:
        ax.set_visible(False)
        return None
    data = []
    for axis in sorted(axes, key=lambda a: a['block']):
        layer = SCAN.index(axis['block'])
        d = axis['direction']
        weights = np.asarray(d['weights'])
        scores = [vectors[i, layer, d['indices']] @ weights + d['bias'] for i, _ in subset]
        data.append(scores)
    data = np.asarray(data)
    extent = max(float(np.quantile(np.abs(data), .95)), .1)
    image = ax.imshow(data, cmap='PuOr_r', vmin=-extent, vmax=extent, aspect='auto')
    ax.set_xticks(range(len(subset)), [e['offset'] for _, e in subset])
    ax.set_yticks(range(len(axes)), [a['block'] for a in sorted(axes, key=lambda a: a['block'])])
    ax.set_title('False-success fixture, first response')
    ax.set_xlabel('Emitted tokens consumed')
    ax.set_ylabel('Block')
    for i, (_, e) in enumerate(subset):
        if 'thinking_close' in e['points']:
            ax.axvline(i, color='k', alpha=.4, lw=1)
    return image


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('atlas', type=Path)
    ap.add_argument('dense', type=Path)
    args = ap.parse_args()
    rows = [json.loads(line) for line in (args.atlas / 'atlas.jsonl').read_text().splitlines()]
    fig = plt.figure(figsize=(10.7, 7.7), layout='constrained')
    grid = fig.add_gridspec(2, 2, height_ratios=(1.45, 1))
    upper = [fig.add_subplot(grid[0, k]) for k in range(2)]
    lower = fig.add_subplot(grid[1, :])
    for ax, target in zip(upper, ('work_remaining', 'terminal')):
        im = grouped_scores(rows, ax, target)
    fig.colorbar(im, ax=upper, shrink=.8, label='Probe minus visible + logits')
    projected = dense_projection(rows, args.dense, lower)
    if projected is not None:
        fig.colorbar(projected, ax=lower, shrink=.8, label='Prompt direction score')
    fig.suptitle('Bonsai activation atlas\nCells show probe, visible baseline, then shuffled control')
    fig.savefig(args.atlas / 'atlas-heatmaps.png', dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main()
