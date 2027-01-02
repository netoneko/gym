"""The four prompts with a scripted worker: where the rules stand, and what is not run again."""
import importlib.util, json, os, subprocess, sys, tempfile
from pathlib import Path
import run as P
sem, tb = P.sem, P.tb
class Said:
    put = None; spent = {}; new = 0; texts = []
    def tokens(self, t): Said.texts.append(t); return [1]
    def ask(self, line): return dict(stopped='answer', action='', calls=[], written='t</think>Done.', words=[1]) if line.startswith('run ') else {}
T = os.listdir(P.nl.NL)[0]; req = (P.nl.NL / T / 'instruction.md').read_text().strip()
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
    for arm in 'ABCD':
        Said.texts = []; r = P.run(Path(d) / arm, T, Said(), 'bonsai', arm, [2, 4]); t = Said.texts[-1]; i = t.index(req); n = [t.count(x) for x in P.R]; where = [t.find(x) > i for x in P.R]
        assert r['end'] == 'answered' and n == dict(A=[0] * 4, B=[1] * 4, C=[1] * 4, D=[0, 1, 0, 1])[arm] and (arm in 'AB' or t[i:].startswith(req + '\n\nNote from the runtime:\n- ')) and not (arm == 'B' and any(where)), (arm, n, where)
    subprocess.run(['chmod', '-R', 'u+rwX', d])
print('ok')
