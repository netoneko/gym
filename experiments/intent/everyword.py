"""everyword.py CAPTURE LONG EVERY VOCAB OUT: the frozen reader at every word of the 454 turns (layer 14, `l_out`), against what the text says so far.

Learned on the 12 search families only, at the word after the thought. Asked, for the one free step of a turn (thought -> work tool, task tool, reply):
how many words before the end of the thought does the score for `add` (task_add against bash) and for `reply` (reply against bash) part, as AUC?
The text's own score at the same word: does what is written so far speak of a list (fork.TALK), and of being finished (DONE)? Lines ending in -main are the
development jobs; -heldout were asked once, with nothing chosen on them. Before the k-th last word a turn must have at least k words, so the turns differ a little."""
import json, re, sys
from pathlib import Path
import numpy as np
from fork import TALK
from longjobs import auc
CLOSE = 248069; DONE = re.compile(r"\b(complete[d]?|finished|all (the )?tasks? (are|is)|successfully|has been|have been|report)\b", re.I)
capture, long, every, vocab, out = map(Path, sys.argv[1:6])
src = open('map.py').read(); sys.argv = ['map.py', str(capture), '--none']; M = {}; exec(src[:src.index("if '--test' not in sys.argv:")], M)
index = {r['id']: r for r in map(json.loads, open(long / 'index.jsonl'))}; words = {r['id']: r['output'] for r in map(json.loads, open(every / 'all.jsonl'))}; V = json.loads(vocab.read_text()); T = {}
for d in (every, every / 'yoga'):
    raw = np.memmap(d / 'values.f32', '<f4', 'r').reshape(-1, 4096); o = 0
    for r in map(json.loads, open(d / 'out.jsonl')):
        if 'id' in r: T.setdefault(r['id'], (r['at'], raw[o:o + len(r['at'])])); o += len(r['at'])
    assert o == len(raw), (d, o, len(raw))
assert set(T) == set(index), (len(T), len(index))
tr = M['have'](M['runs']('search', ['plain']), 'closed'); y = M['label'](tr); X = M['values'](tr, 'closed', 'l_out-14').astype(np.float32); m, s = X.mean(0), X.std(0) + 1e-6; A = (X - m) / s; K = A @ A.T
W = A.T @ np.linalg.inv(K + .1 * np.trace(K) / len(tr) * np.eye(len(tr))) @ (2. * np.eye(6)[y] - 1); add, reply = M['OPS'].index('add'), M['OPS'].index('reply'); rows = []
for i, (at, v) in T.items():
    o = words[i]
    if CLOSE not in o: continue
    c = o.index(CLOSE); assert at[c + 1] == c + 1; S = (np.asarray(v[:c + 2]) - m) / s @ W; so_far = [''.join(V[w] for w in o[:k]) for k in range(c + 2)]
    rows.append(dict(id=i, split=index[i]['split'], first=index[i]['first'], template=index[i]['template'], c=c, score=S, text=np.array([[len(TALK.findall(t)), len(DONE.findall(t))] for t in so_far])))
res = {}
for split in ('main', 'heldout'):
    Q = [r for r in rows if r['split'] == split]
    for name, op, col, yes in (('add', add, 0, 'task_add'), ('reply', reply, 1, 'reply')):
        print(f"\n{name}-{split}: words before the end of the thought (0: after it), turns, reader, text")
        for k in (0, 1, 2, 3, 5, 8, 12, 16, 24, 32, 48):
            R = [r for r in Q if r['c'] + 1 - k >= 0]; a, b = [r for r in R if r['first'] == yes], [r for r in R if r['first'] == 'bash']; g = lambda P: [r['score'][r['c'] + 1 - k][op] for r in P]; t = lambda P: [r['text'][r['c'] + 1 - k][col] for r in P]
            res[f'{name}-{split}-{k}'] = q = [len(a), len(b), auc(g(a), g(b)), auc(t(a), t(b))]; print(f"  {k:3}  {q[0]:3}/{q[1]:3}  {q[2]:.2f}  {q[3]:.2f}")
out.write_text(json.dumps(res, indent=1))
