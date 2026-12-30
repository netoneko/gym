"""neurons_check.py CAPTURE BLOCKS MAP: made after the map was seen. Are the 20 belief neurons more than a clock? Compared with the number of the turn and the length of the prompt, on all jobs and on harder pairs."""
import json, sys
from pathlib import Path
import numpy as np
from neurons import auc, label, load, units
root, blocks, found = Path(sys.argv[1]), [int(b) for b in sys.argv[2].split(',')], json.load(open(sys.argv[3]))['belief']
E, X = load(root, len(blocks), 12288)
ids = [blocks.index(int(n['neuron'].split('.')[0])) * 12288 + int(n['neuron'].split('.')[1]) for n in found]; sign = np.array([n['sign'] for n in found])
y = np.array([label(e, 'belief', None) for e in E]); t = np.array([e['template'] for e in E]); held = np.array([e['split'] == 'heldout' for e in E]); left = np.array([e['labels']['work_remaining'] for e in E]); turn = np.array([e['turn'] for e in E], float); size = np.array([e['prefix_tokens'] for e in E], float)
Z = X[:, ids]; m = ~held; score = ((Z - Z[m].mean(0)) / Z[m].std(0) * sign).mean(1)
W = np.stack([score, turn, size, Z[:, 0] * sign[0]], 1)
print('pairs of templates, ordered right:   20 neurons, turn, length, best neuron alone')
for name, k in (('held-out, all', held), ('held-out, after the first turn', held & (turn > 0)), ('held-out, nothing left to do: stop or go on', held & ~left), ('main, nothing left to do: stop or go on', m & ~left), ('main, work left: stop (wrongly) or go on', m & left & (turn > 0)), ('held-out, work left: the same', held & left & (turn > 0))):
    if not (y & k).any() or not (~y & k).any(): print(f'{name}: no pairs'); continue
    u, c = units(W[k], y[k], t[k]); print(f'{name:45} {c.sum():3} / {(~c).sum():3}  ', *(f'{v:.2f}' for v in auc(u, c)))
a, b = score[m & y], score[m & ~y]; cut = (np.quantile(a, .05)); print('main: threshold at 95 % of the stops lets through', f'{(b >= cut).mean():.2f} of the others; held-out: stops caught {(score[held & y] >= cut).mean():.2f}, false alarms {(score[held & ~y] >= cut).mean():.2f}')
layers = {}
for n in found: layers[n['neuron'].split('.')[0]] = layers.get(n['neuron'].split('.')[0], 0) + 1
print('layers of the 20:', layers)
