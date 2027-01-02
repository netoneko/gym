"""The tries with a scripted worker and a scripted GLM, in real machines."""
import json, os, shutil, subprocess, tempfile
from pathlib import Path
import run as R
from run import sem, tb, nl
class Said:
    put = None; spent = {}; new = 0
    class p: kill = staticmethod(lambda: None)
    def __init__(self, *script): self.script, self.seeds, self.seen = list(script), [], []
    def tokens(self, t): self.seen.append(t); return [1]
    def ask(self, line):
        if line.startswith('seed '): self.seeds.append(int(line[5:]))
        if line.startswith('load '): self.item = self.script.pop(0)
        if not line.startswith('run '): return {}
        text, calls, stop = self.item; return dict(stopped=stop, action='x' if calls else 'malformed', calls=[dict(op=o, args=a) for o, a in calls], written=text, words=[1])
act = lambda *C: ('t</think><tool_call>', [('bash', dict(command=x)) for x in C], 'action'); talk = lambda t='Done.': ('t</think>' + t, [], 'answer'); bad = ('t</think><tool_call> x', [], 'action'); T = 'nl-4868'; N = f'bonsai/{T}'; mark = 'echo x >> n; wc -l < n'
tools = [t['function']['name'] for t in R.case.joined.TOOLS]; assert not {'done', 'error'} & set(tools)
def glm(*V):
    V = list(V)
    def post(body, until, d): asked.append(body['messages'][1]['content']); x = V.pop(0); return (None, 'time') if x is None else (dict(choices=[dict(message=dict(role='assistant', content='', tool_calls=[dict(id='g', function=dict(name=x[0], arguments=json.dumps(x[1])))]))], usage=dict(prompt_tokens=1, completion_tokens=1)), None)
    return post
say = lambda v, turn=0, rule='': ('diagnose', dict(verdict=v, turn=turn, kind='other', evidence='e', confidence='low', rule=rule)); RULE = 'Folders hold folders.'
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
    d = Path(d)
    try:
        rec = Said(act(mark), act(mark), talk('The answer.')); r = sem.Run(d / 'x', T, rec, 'A').first(); assert r.row['end'] == 'answered' and r.row['turns'] == 3; (d / 'runs/bonsai').mkdir(parents=True); shutil.move(d / 'x/A', d / f'runs/bonsai/{T}-plain'); runs = d / 'runs'
        def finding(k, *V):
            global asked; asked = []; sem.post = glm(*V); R.read(d / k, runs, N); return json.loads((d / k / N.replace('/', '-') / 'finding.json').read_text())
        f = finding('a', ('look', dict(when='now', command='cat n')), say('incorrect', 2, RULE)); assert f['usable'] and f['turn'] == 2 and f['looks'] == 1 and f['differs'] == 0 and 'n: new' in asked[0] and 'The answer.' in asked[0] and '--- turn 2' in asked[0], f
        f2 = finding('b', say('incorrect', 9, RULE), say('incorrect', 1, 'Use grep.'), say('incorrect', 1, 'See "x"')); assert f2['verdict'] == 'incorrect' and not f2['usable'] and f2['rule'] is None and len(f2['refused']) == 3, f2
        assert finding('c', say('uncertain'))['usable'] is False and finding('e', None)['verdict'] == 'abstained' and finding('g', say('correct'))['usable'] is False
        go = lambda k, s, arm, f=f: R.attempt(d / k, runs, N, s, arm, 101, f)
        # back to before turn 2: what ran in turn 1 is there once, what came later is not; the new call runs once; a plain answer ends it
        for arm, words in (('P', sem.NEUTRAL), ('G', 'Note from the runtime: ' + RULE)):
            s = Said(act(mark), talk()); x = go(arm, s, arm); assert x['end'] == 'answered' and [q['result'][0] for q in x['did']] == ['1', '2'] and s.seeds == [101, 101] and x['differs'] == 0 and words in s.seen[-1] and 'The answer.' not in s.seen[-1], x
        # from the end: both marks are there, nothing is run again, nothing is put back
        s = Said(act(mark), talk('New.')); x = go('F', s, 'F'); assert [q['result'][0] for q in x['did']] == ['1', '2', '3'] and x['answer'] == 'New.' and RULE in s.seen[-1] and 'The answer.' in s.seen[-1], x
        # a file its owner may not read is copied like the others, and keeps its mode
        q = tb.Machine('nl', d / 'u', tb.agent(d / 'u/agent')); q.sh('cd /testbed; echo hid > grp; chmod 060 grp'); stab = R.stab; stab.save(q, d / 'u/keep'); z = sem.snap(q)['grp']; assert z[1] == '60' and z[2] == 4; q.sh('rm /testbed/grp'); stab.load(q, d / 'u/keep'); assert q.sh('cd /testbed; stat -c %a grp; cat grp')[1].split() == ['60', 'hid']; q.down()
        # words at once are an end; a call that cannot be read is one too
        assert go('w', Said(talk('x')), 'P')['end'] == 'answered' and go('m', Said(bad), 'P')['end'] == 'malformed'
    finally: subprocess.run(['chmod', '-R', 'u+rwX', str(d)])
print('ok')
