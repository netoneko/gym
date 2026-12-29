"""steer.py CAPTURES OUT POINT LAYER GENERATE DOSES: add a direction to l_out-LAYER of the last token and see what the model does.

Five folds: the direction (mean of tasks that called again minus mean of those that stopped) never saw the task it is tried on. Controls of
the same length: two Gaussian directions and two mean differences under shuffled labels. A dose of 1 is the whole distance between the means."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scores import load
from states import HOST, Reader, remote

folder, out, point, layer, generate = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
doses = [float(x) for x in sys.argv[6].split(',')]
rows, _ = load(folder, f'decision-bash-{point}')
y, x = np.array([r['label'] for r in rows]), np.stack([r['hooks'][f'l_out-{layer}'] for r in rows]).astype(float)
rng = np.random.default_rng(2512)
fold = np.empty(len(rows), int)
for k in (0, 1):
    i = np.flatnonzero(y == k)
    fold[rng.permutation(i)] = np.arange(len(i)) % 5


def difference(x, y):
    return x[y == 1].mean(0) - x[y == 0].mean(0)


with open(out, 'w') as f:
    for k in range(5):
        train, test = fold != k, np.flatnonzero(fold == k)
        fit = difference(x[train], y[train])
        size = np.linalg.norm(fit)
        controls = [rng.normal(size=fit.size) for _ in range(2)] + [difference(x[train], rng.permutation(y[train])) for _ in range(2)]
        unit = dict(fit=fit/size, **{n: c/np.linalg.norm(c) for n, c in zip(('gauss1', 'gauss2', 'shuffle1', 'shuffle2'), controls)})
        names, deltas = [('zero', 0)], [np.zeros_like(fit)]
        for n, u in unit.items():
            for d in doses:
                for s in (1, -1):
                    names.append((n, s*d)); deltas.append(u*size*s*d)
        subprocess.run([*HOST, f'cat > /tmp/act.{point}'], input=np.stack(deltas).astype('<f4').tobytes(), check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        raw = Path(str(out) + f'.{k}')
        remote(f'steer WATCH {layer} /tmp/act.{point} {generate}', [rows[i]['prompt'] for i in test], raw)
        for i, r in zip(test, Reader(raw).steered(), strict=True):
            f.write(json.dumps(dict(task=rows[i]['task'], label=int(y[i]), fold=k, norm=size, state=float(np.linalg.norm(x[i])), margin=rows[i]['margin'],
                                    trials=[dict(direction=n, dose=d, **t) for (n, d), t in zip(names, r['trials'], strict=True)])) + '\n')
        f.flush(); raw.unlink()
        print('fold', k, len(test), flush=True)
print('STEER-DONE', flush=True)
