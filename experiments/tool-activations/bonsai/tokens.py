"""tokens.py MODEL: the tool tokens' rows in the ternary output head and embedding, and what can be told from them."""
import mmap
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from weights import read

with open(sys.argv[1], 'rb') as f:
    mem = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    meta, tensors, start = read(mem)
text = meta['tokenizer.ggml.tokens']
want = ['<tool_call>', '</tool_call>', '<tool_response>', '</tool_response>', '<think>', '</think>', '<|im_end|>', '<|im_start|>', 'bash', 'The']
ids = [text.index(t) for t in want]
print(dict(zip(want, ids)))
for name in ('output.weight', 'token_embd.weight'):
    (w, v), kind, off = tensors[name]
    b = np.frombuffer(mem, np.uint8, v*w//64*18, start + off).reshape(v, w//64, 18)
    def rows(i):
        c = ((b[i][..., 2:, None] >> np.array([0, 2, 4, 6], dtype=np.uint8)) & 3).reshape(len(i), -1, 64).astype(np.float32) - 1
        return (c*b[i][..., :2].copy().view('<f2').astype(np.float32)).reshape(len(i), w)
    # inner products are the same before and after the orthogonal transform
    r, sample = rows(np.array(ids)), rows(np.random.default_rng(2512).choice(v, 4000, replace=False))
    n = np.linalg.norm(r, axis=1); s = np.linalg.norm(sample, axis=1)
    print(name, 'norms', np.round(n, 3).tolist(), '| sample median', round(float(np.median(s)), 3), 'zeros', round(float((r == 0).mean()), 3))
    c = (r/n[:, None]) @ (r/n[:, None]).T
    print('  cosine with <tool_call>', dict(zip(want, np.round(c[0], 3).tolist())), '| sample 95% within', np.round(np.quantile((sample/s[:, None]) @ (r[0]/n[0]), [.025, .975]), 3).tolist())
