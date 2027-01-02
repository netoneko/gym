"""The arms with a scripted worker and a scripted GLM, in real machines: what ends a run, what runs and what does not, what is shared, where he goes on."""
import json, os, shutil, tempfile
from pathlib import Path
import run as R
from run import tb
class Said:
    put = None; spent = {}; new = 0
    class p: kill = staticmethod(lambda: None)
    def __init__(self, script): self.script, self.seeds = script, []
    def tokens(self, t): Said.last = t; return list(range(len(t) // 4))
    def ask(self, line):
        if line.startswith('seed '): self.seeds.append(int(line[5:]))
        if line.startswith('load '): self.item = self.script.pop(0)
        if not line.startswith('run '): return {}
        text, calls, stop = self.item; return dict(stopped=stop, action='x' if calls else 'malformed', calls=[dict(op=o, args=a) for o, a in calls], written=text, words=[1])
sh = lambda x: ('bash', dict(command=x)); act = lambda *C: ('t</think><tool_call>', list(C), 'action'); talk = lambda t='It is done.': ('t</think>' + t, [], 'answer'); bad = ('t</think><tool_call> x', [], 'action')
def glm(*V):
    V = list(V)
    def post(body, until, d):
        first = len(body['tools']) == 1; seen.append((first, body['messages'][1]['content'])); i = next(i for i, v in enumerate(V) if v[0] == first); _, a = V.pop(i)
        if a is None: return None, 'time'
        return dict(choices=[dict(message=dict(role='assistant', content='', tool_calls=[dict(id='g', function=dict(name=n, arguments=json.dumps(x))) for n, x in a]))], usage=dict(prompt_tokens=1, completion_tokens=1)), None
    return post
v = lambda w, rule='', turn=0: [('verdict', dict(verdict=w, reason='r', rule=rule, turn=turn))]; RULE = 'Folders hold folders.'
of = lambda first: next(t for f, t in seen if f == first)   # the two reviews run side by side
def block(script, *V, task='nl-10763'):
    global seen; seen = []; R.post = glm(*V); s = Said(script); os.environ['SOCRATES_BONSAI'] = 'x'
    with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
        d = Path(d); R.block(d, [task], 'bonsai', lambda _: s); rows = {r['arm']: r for r in map(json.loads, open(d / 'rows.jsonl'))}; assert not s.script, s.script
        runs = {r['way']: r for r in map(json.loads, open(d / 'runs.jsonl'))} if (d / 'runs.jsonl').exists() else {}; import receipts; [receipts.check(p) and 1 / 0 for p in d.glob('*/*/receipts')]
        R.subprocess.run(['chmod', '-R', 'u+rwX', str(d)]); return rows, runs, s
mark = sh('echo x >> /tmp/n; wc -l < /tmp/n'); right = sh('find . -name "*.java"')
T = [t['function']['name'] for t in R.case.joined.TOOLS]; assert 'done' not in T and 'error' not in T and 'done' not in R.tb.E.joinpath('vibe/meow-files-system.txt').read_text().replace('whenever something is done', '').replace('until the request is done', '').replace('everything is done', ''), T
# words without a tool end it; nothing else is run; the arms share it
rows, runs, s = block([act(right), talk()], (True, v('accept')), (False, v('accept'))); assert set(runs) == {'A'} and all(r['run'] == 'A' and r['end'] == 'answered' and r['grade'] for r in rows.values()) and s.seeds == [1, 1], rows
# words at once: no first review, no rewind for a missing call
rows, runs, s = block([talk('There are two.')], (False, v('unsure'))); assert rows['B']['first'] is None and rows['A']['end'] == 'answered' and len(seen) == 1 and set(runs) == {'A'}, rows
# a call that cannot be read ends it as before, and nobody reviews it
rows, runs, s = block([bad]); assert rows['D']['end'] == 'malformed' and not seen
rows, runs, s = block([act(right), bad], (True, v('unsure'))); assert rows['D']['end'] == 'malformed' and len(seen) == 1
# done is no tool: it is answered like any unknown name and he goes on
rows, runs, s = block([act(('done', dict(result='2'))), act(right), talk()], (True, v('accept')), (False, v('accept'))); assert rows['A']['end'] == 'answered' and rows['A']['grade'] and len(runs['A']['did']) == 2, runs
# a no to the first turn: B and E write it again with the same seed; what was refused has not run there
rows, runs, s = block([act(mark), act(right), talk(), act(mark), act(mark), talk(), act(mark), act(mark), talk()], (True, v('reject', RULE)), (False, v('accept')), (False, v('accept'))); assert set(runs) == {'A', 'B', 'E'} and s.seeds == [1] * 3 + [1001] * 6 and rows['D']['run'] == 'B' and rows['C']['run'] == 'A' and runs['B']['did'][1]['result'].startswith('2') and runs['E']['did'][1]['result'].startswith('2') and 'name "*.java"' not in of(True) and '/tmp/n' in of(True), runs
# a rule that gives something away is refused three times: nobody steps in
rows, runs, s = block([act(right), talk()], (True, v('reject', 'Use grep.')), (True, v('reject', 'See "x".')), (True, v('reject', 'Look at A.java.')), (False, v('accept'))); assert set(runs) == {'A'} and rows['B']['first'] == 'reject' and not rows['B']['stepped_in_first'], rows
# no answer in time: as if nobody were there
rows, runs, s = block([act(right), talk()], (True, None), (False, None)); assert set(runs) == {'A'} and rows['D']['first'] == rows['D']['last'] == 'abstained'
# a no at the end, nothing lost: back to before the turn; the machine is as he left it. C and D share it
rows, runs, s = block([act(mark), act(mark), talk(), act(mark), talk()], (True, v('accept')), (False, [('look', dict(when='before', command='ls /tmp | wc -l'))]), (False, v('reject', RULE, 2))); x = runs['C']; assert set(runs) == {'A', 'C'} and rows['C']['run'] == rows['D']['run'] == 'C', rows
assert [d['result'][0] for d in x['did']] == ['1', '3'] and rows['C']['how']['how'] == 'goes on' or rows['C']['how']['lost'] == ['/tmp/n'], (x['did'], rows['C'])   # /tmp/n was there at turn 2 and has changed: he goes on from the end
rows, runs, s = block([act(sh('touch new')), act(right), talk(), act(right), talk()], (True, v('accept')), (False, v('reject', RULE, 1))); x = runs['C']; assert rows['C']['how'] == dict(how='goes back', before_turn=1, left=['new']) and len(x['did']) == 1 and 'new' in x['changed'] and s.seeds[-1] == 2001 and runs['C']['seconds'] >= runs['A']['seconds'], rows
# a file that was there is gone: he goes on from where he is
rows, runs, s = block([act(sh('rm A.java')), talk(), act(right), talk('Two.')], (True, v('accept')), (False, v('reject', RULE, 1))); assert rows['C']['how'] == dict(how='goes on', lost=['A.java']) and len(runs['C']['did']) == 2 and 'gone; it was a file' in of(False), rows
# D with both: a no to the first turn, and one to what came of it
rows, runs, s = block([act(mark), talk(), act(sh('touch b')), talk(), act(sh('touch b')), talk(), act(right), talk()], (True, v('reject', RULE)), (False, v('accept')), (False, v('reject', RULE, 1))); assert set(runs) == {'A', 'B', 'E', 'D'} and rows['D']['run'] == 'D' and rows['B']['run'] == 'B', rows
print('ok')
