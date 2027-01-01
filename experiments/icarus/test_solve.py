"""test_solve.py: the loop of solve.py with a made-up Bonsai: he repeats himself until he is taken back, and each strategy is used once. No model; needs ROOT."""
import json, os, sys, tempfile
from pathlib import Path
import joined, live, solve
from receipts import check
class Fake:
    put = None; new = read = 0; spent = {}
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
# The seat from the first turn on, with a made-up GLM too: lets him work, goes back, stops too early, accepts the answer.
import seat
SAY = iter([('run', dict(turns=3)), ('observe', dict(checkpoint='b0:3')), ('branch', dict(checkpoint='b0:1', strategy='R2', seed=5)), ('run', dict(turns=40)), ('stop', None)]); last = []
def chat(M, s=None):
    n, a = next(SAY); a = dict(checkpoint=s.now.name, why='done') if a is None else a; return dict(choices=[dict(message=dict(role='assistant', content='', tool_calls=[dict(id='c', type='function', function=dict(name=n, arguments=json.dumps(a)))]))], usage=dict(prompt_tokens=1, completion_tokens=1))
seat.chat = chat
with tempfile.TemporaryDirectory() as t:
    o = Path(t) / 'o'; seat.live_run(o, 'meeting', 1); r = json.loads((o / 'row.json').read_text()); assert r['end'] == 'answered' and r['answer'] == 'That is it.' and [b['strategy'] for b in r['branches']] == [None, 'R2'] and not check(o / 'receipts'), r; log = json.loads((o / 'glm.json').read_text()); assert 'seconds]' in log[1 - 1]['results'][0] and 'Prompt:' in log[1]['results'][0]; print('ok seat')
# A job on the web: his requests get out and are written down, and the strategies that do not fit are refused.
class Web(Fake):
    def ask(self, x):
        if not x.startswith('run'): return {}
        self.n += 1
        if self.n > 9: return dict(stopped='answer', action='reply', calls=[], words=[1], written='done\n</think>\n\nhttps://example.com/x.iso')
        return dict(stopped='action', action='x', words=[1], written='hm\n</think>\n\n', calls=[dict(op='bash', args=dict(command=f'echo {self.n}' if self.n == 1 else 'curl -sI http://www.iana.org/ | head -1'))])
live.Socrates = Web
with tempfile.TemporaryDirectory() as t:
    o = Path(t) / 'o'; solve.main(o, 'netbsd', 1); r = json.loads((o / 'row.json').read_text()); R = [json.loads(l) for l in (o / 'receipts/receipts.jsonl').read_text().splitlines()]; assert not check(o / 'receipts') and [(h['strategy'], h['at']) for h in r['rewinds']][:1] == [('R2', 'b0:1')] and any(x['kind'] == 'refused' and x['strategy'] == 'R7' for x in R) and not any(h['strategy'] == 'R7' for h in r['rewinds']), r['rewinds']
    C = [json.loads(l) for l in (o / 'work/web/connections.jsonl').read_text().splitlines()]; assert C and all(c['host'] == 'www.iana.org' and c['turn'] for c in C), C; print('ok web', [(h['strategy'], h['at']) for h in r['rewinds']])
# Rules version 2: writes a file, then looks at the same thing in ever new words. Once he is asked whether he is done; then back to before the first such turn; version 1 and no rules let him go on.
class Stuck(Fake):
    def ask(self, x):
        if not x.startswith('run'): return {}
        self.n += 1
        if self.n == 1: c = dict(op='write_text', args=dict(path='/testbed/top.csv', text='x\n'))
        elif self.n > 24: return dict(stopped='answer', action='reply', calls=[], words=[1], written='done\n</think>\n\nThat is it.')
        else: c = dict(op='bash', args=dict(command=f'cat top.csv; true {self.n}'))
        return dict(stopped='action', action='x', words=[1], written='hm\n</think>\n\n', calls=[c])
live.Socrates = Stuck
for rules in (0, 1, 2):
    with tempfile.TemporaryDirectory() as t:
        o = Path(t) / 'o'; solve.main(o, 'traffic', 1, rules); r = json.loads((o / 'row.json').read_text()); H = [(h['kind'], h['strategy'], h['at']) for h in r['rewinds']]; assert not check(o / 'receipts') and r['grade'][0] == 'wrong' and r['rules'] == rules
        # Turn 2 shows the new line x; 3 to 7 bring nothing: asked at 7 (five of the last six). Again at 12: back to before the first of these.
        assert (not H and not r['asked']) if rules < 2 else ([a['at'] for a in r['asked']] == ['b0:7'] and H[0] == ('stale', 'RF', 'b0:7')), (rules, r['asked'], H); print('ok rules', rules, r['asked'], H[:3])
