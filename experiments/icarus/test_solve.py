"""test_solve.py: the loop of solve.py with a made-up Bonsai: he repeats himself until he is taken back, and each strategy is used once. No model; needs ROOT."""
import json, os, sys, tempfile
from pathlib import Path
import joined, live, solve
from receipts import check
class Fake:
    put = None; new = read = 0
    def __init__(self, *_): self.n = 0
    def tokens(self, t): return [0] * (len(t) // 4)
    def ask(self, x):
        if not x.startswith('run'): return {}
        self.n += 1; w = self.n % 4 == 1 and self.n < 12
        if self.n > 21: return dict(stopped='answer', action='reply', calls=[], words=[1], written='done\n</think>\n\nThat is it.')
        return dict(stopped='action', action='x', words=[1], written='hm\n</think>\n\n', calls=[dict(op='write_text', args=dict(path='/testbed/slots.csv', text=f'start,end\n{self.n}\n')) if w else dict(op='bash', args=dict(command='cat slots.csv'))])
live.Socrates = Fake; os.environ['SOCRATES'] = 'none'
with tempfile.TemporaryDirectory() as t:
    solve.main(Path(t) / 'o', 'meeting', 1); r = json.loads((Path(t) / 'o/row.json').read_text()); S = [h['strategy'] for h in r['rewinds']]; assert r['end'] == 'answered' and r['grade'][0] == 'wrong' and not r['right'] and {'R2', 'R7', 'R4', 'R6'} <= set(S), (S, r); assert not check(Path(t) / 'o/receipts'); print('ok', S)
