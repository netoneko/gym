"""lens.py MODEL CAPTURES NAME: read every layer's residual with the output head, outside llama.cpp, and check the last against it."""
import json
import mmap
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from weights import read
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scores import auc, load
from states import WATCH


def hadamard(x):
    n, x = x.shape[-1], x.copy()
    h = 1
    while h < n:
        x = x.reshape(*x.shape[:-1], -1, 2, h) if x.ndim == 2 else x
        a, b = x[..., 0, :].copy(), x[..., 1, :].copy()
        x[..., 0, :], x[..., 1, :] = a + b, a - b
        x = x.reshape(len(x), n)
        h *= 2
    return x / np.sqrt(n)


rows, _ = load(Path(sys.argv[2]), sys.argv[3])
with open(sys.argv[1], 'rb') as f:
    mem = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)  # arrays keep pointing into it, so it is never closed
    meta, tensors, start = read(mem)
    (width, vocab), kind, offset = tensors['output.weight']
    assert kind == 42
    norm = np.frombuffer(mem, '<f4', width, start + tensors['output_norm.weight'][2])
    widths = meta['prism.hadamard.sign_widths']; at = sum(widths[:widths.index(width)])
    signs = np.array(meta['prism.hadamard.sign_values'][at:at+width], dtype=np.float32)
    x = np.stack([r['norm'] for r in rows] + [r['hooks'][f'l_out-{i}']/np.sqrt((r['hooks'][f'l_out-{i}']**2).mean() + 1e-6)*norm for i in range(32) for r in rows])
    # the sign and transform order that reproduces llama.cpp's own logits is the right one
    forms = {'signs, transform': hadamard(x*signs), 'transform, signs': hadamard(x)*signs}
    best = {}
    blocks = np.frombuffer(mem, np.uint8, vocab*width//64*18, start + offset).reshape(vocab, width//64, 18)
    for name, q in forms.items():
        n = len(rows) if name not in best else len(q)
        def logits(q, ids):
            b = blocks[ids]; d = b[..., :2].copy().view('<f2').astype(np.float32)
            c = ((b[..., 2:, None] >> np.array([0, 2, 4, 6], dtype=np.uint8)) & 3).reshape(len(b), -1, 64).astype(np.float32) - 1
            return (c*d).reshape(len(b), width) @ q.T
        own = np.array([[r['call'], r['end']] for r in rows]).T
        error = np.abs(logits(q[:len(rows)], np.array(WATCH)) - own).max()
        print(f'{name}: largest difference from llama.cpp {error:.4f}', file=sys.stderr)
        best[error] = q
    q = best[min(best)]
    call = logits(q, np.array(WATCH[:1]))[0]
    top, tok = np.full(len(q), -np.inf, np.float32), np.zeros(len(q), int)
    for i in range(0, vocab, 4096):
        ids = np.arange(i, min(vocab, i+4096)); l = logits(q, ids); l[ids == WATCH[0]] = -np.inf
        j = l.argmax(0); v = l.max(0); better = v > top; top[better], tok[better] = v[better], ids[j[better]]
margin = (call - top)[len(rows):].reshape(32, len(rows)); y = np.array([r['label'] for r in rows])
print('layer, AUC of the call margin, mean margin when it called, when it stopped, calls ranked first of each')
for i, m in enumerate(margin):
    print(f'{i:2} {auc(m, y):.3f} {m[y == 1].mean():7.2f} {m[y == 0].mean():7.2f}  {int((m[y == 1] > 0).sum())}/{int(y.sum())} {int((m[y == 0] > 0).sum())}/{int((1-y).sum())}')
