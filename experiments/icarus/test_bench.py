"""test_bench.py: bench.py as it is started, with a made-up Bonsai: two jobs are done and share one model, a broken one is written down and the next gets a new model. Needs ROOT."""
import json, os, runpy, sys, tempfile
from pathlib import Path
import joined, live
made = []
class Fake:
    put = None; new = read = 0; spent = {}
    def __init__(self, *_): made.append(self); self.n = 0
    def tokens(self, t): return [0] * (len(t) // 4)
    def ask(self, x):
        if not x.startswith('run'): return {}
        self.n += 1
        if self.n == 3: raise RuntimeError('gone')
        return dict(stopped='answer', action='reply', calls=[], words=[1], written='done\n</think>\n\nThat is it.')
live.Socrates = Fake; os.environ['SOCRATES'] = 'none'
with tempfile.TemporaryDirectory() as t:
    sys.argv = ['bench.py', t + '/o', '1', 'traffic:1', 'settle:1', 'meetup:1', 'roman:1']; runpy.run_path(str(joined.H / 'bench.py'), run_name='__main__'); R = [json.loads(l) for l in (Path(t) / 'o/rows.jsonl').read_text().splitlines()]
    assert [r['end'] for r in R] == ['answered', 'answered', 'broken', 'answered'] and len(made) == 2 and all(r['grade'][0] == 'wrong' for r in R if r['end'] != 'broken'), R; print('ok', len(made), 'models')
