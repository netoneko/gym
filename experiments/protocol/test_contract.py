"""The contract with a scripted Bonsai in the real machine: what ends a run, what does not, and that nothing runs twice."""
import json, os, tempfile, time
from pathlib import Path
import contract as c
from contract import tb, joined
class Said:
    """Says what it is told to. An item: (words, calls, how it stopped). A call ends the turn, as in Socrates."""
    put = None; spent = {}; new = 0
    def __init__(self, *script): self.script, self.seeds, self.runs = list(script), [], 0
    def tokens(self, t): return list(range(len(t) // 4))
    def ask(self, line):
        if line.startswith('seed '): self.seeds.append(int(line[5:]))
        if line.startswith('load '): self.item, self.at = self.script.pop(0), 0
        if not line.startswith('run '): return {}
        self.runs += 1; text, calls, stop = self.item; n = len(text.split()); self.at = min(n, self.at + int(line[4:])); over = self.at >= n
        return dict(stopped=stop if over else 'limit', action='x' if calls else None, calls=[dict(op=o, args=a) for o, a in calls] if over else [], written=' '.join(text.split(' ')[:self.at]) if not over else text, words=list(range(self.at)))
sh = lambda x: ('bash', dict(command=x)); add = sh('echo x >> n; wc -l < n'); done = ('done', dict(result='42')); talk = ('t</think>It is 42.', [], 'answer'); act = lambda *C: ('t</think><tool_call>', list(C), 'action')
def run(*script, protocol=True, w1=None, ends=('done',), limit=60, **more):
    with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
        d = Path(d); s = Said(*script); J = c.Contract(s, d / 'w', tb.Journal(d / 'r'), 'nl'); J.ends = ends; st = J.start('s', 'do'); r = c.go(J, st, 1, limit, protocol, w1, **more); r['n'] = J.m.sh('cat /testbed/n 2>/dev/null | wc -l')[1].strip(); r['seeds'], r['left'], r['runs'] = s.seeds, len(s.script), s.runs; J.m.down(); import receipts; assert not receipts.check(d / 'r'), receipts.check(d / 'r'); return r
E = lambda r: (r['end'], r['answer'], r['n'])
r = run(act(add), act(done)); assert E(r) == ('done', '42', '1') and r['seeds'] == [1, 1] and not r['dropped'], r
r = run(act(add), act(done), talk); assert r['left'] == 1                                                    # nothing after done
r = run(act(add), talk, talk, act(done)); assert E(r) == ('done', '42', '1') and r['seeds'] == [1, 1, 1001, 1002] and len(r['dropped']) == 2, r   # words are no end; the call before them is not run again
r = run(act(add), talk, talk, talk, act(done)); assert E(r) == ('protocol', '', '1') and r['saved'] == ['It is 42.'] * 3 and r['left'] == 1, r
r = run(act(add), talk, talk, act(done), tell=True); M = r['state'].messages; assert E(r) == ('done', '42', '1') and sum(c.UNSENT in (m['content'] or '') for m in M) == 1, r   # told once
r = run(talk, act(add), talk, act(add), talk); assert E(r) == ('protocol', '', '2'), r                      # two tries for a task, not for a place
r = run(act(add, done)); assert E(r) == ('done', '42', '1'), r                                              # calls before it run, in order
r = run(act(add, add, done)); assert E(r) == ('done', '42', '2'), r
for bad in (act(done, add), act(done, done), act(('done', {})), act(('done', dict(result=3))), act(add, ('done', dict(result='4', more='x'))), act(add, ('error', dict(reason='x')))):
    r = run(bad, act(done)); assert E(r) == ('done', '42', '0') and r['dropped'][0]['why'] == 'refused', r    # nothing of a refused turn runs
r = run(*[('t <tool_call>', [], 'action')] * 3); assert r['end'] == 'malformed' and r['n'] == '0' and len(r['dropped']) == 3, r
r = run(act(add), act(('error', dict(reason='no way'))), ends=('done', 'error')); assert r['end'] == 'error' and r['n'] == '1', r
long = 'w ' * 1500; r = run((long + '</think>x', [], 'answer'), act(done), w1=1024); assert r['end'] == 'done' and r['dropped'] == [dict(r['dropped'][0], why='actionless', written=1024)], r   # stopped at 1,024, not after
r = run(*[(long, [], 'answer')] * 3, act(done), w1=1024); assert r['end'] == 'actionless' and r['left'] == 1 and [d['written'] for d in r['dropped']] == [1024] * 3, r
r = run(('t</think><tool_call> ' + long, [add], 'action'), act(done), w1=1024); assert E(r) == ('done', '42', '1') and not r['dropped'], r   # a long call is left alone
r = run(act(add), talk, protocol=False); assert E(r) == ('answered', 'It is 42.', '1'), r                    # as before
assert joined.LIMITS == dict(turn=4096, thought=256, together=True)
t0 = time.time(); r = run(act(sh('sleep 9')), act(done), limit=1); assert r['end'] == 'deadline' and time.time() - t0 < 8, r
print('ok')
