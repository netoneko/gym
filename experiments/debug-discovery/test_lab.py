"""The workbench with a scripted worker, in real machines: what each mode starts from, what stays hidden, what is used up."""
import json, os, tempfile, subprocess
from pathlib import Path
import lab
class Said:
    put, spent, new = None, {}, 0
    def __init__(self, *s): self.script, self.seen = list(s), []
    def tokens(self, t): self.seen.append(t); return [1]
    def ask(self, l):
        if l.startswith('load '): self.item = self.script.pop(0)
        if not l.startswith('run '): return {}
        t, C, stop = self.item; return dict(stopped=stop, action='x' if C else '', calls=[dict(op='bash', args=dict(command=a)) for a in C], written=t, words=[1])
act = lambda a: ('t</think><tool_call>', [a], 'action'); talk = lambda t: ('t</think>' + t, [], 'answer'); more = lambda m, k=0, text='': dict(mode=m, turn=k, text=text, seed=5, hypothesis='h', strategy='s', hint_class='general')
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
    d = Path(d)
    try:
        L = lab.Lab(d / 'a', 'case-4'); N = len(L.turns); S = []; L.gpu = lambda f: (f(S[-1]), 1.0, 2.0)
        assert 'Exit status: 0' in L.call('look', dict(after_turn=0, command='touch x; ls')) and 'x' not in L.call('look', dict(after_turn=0, command='ls')).split()   # a copy each time
        ls = 'find . -printf "%m %u %g %p %l\\n" | sort | md5sum'   # case-4 changes its machine, most short ones only read
        first = L.look(0, ls); end = L.look(-1, ls); assert first != end
        for m, k, machine, text in (('back', 1, first, 'MARK'), ('back_keep_machine', 1, end, 'MARK'), ('forward', 0, end, 'MARK'), ('new_conversation', 0, end, '')):
            if L.n['try_worker'] == 3: L.n['try_worker'] = 0
            S.append(Said(act(ls), talk('Done so.'))); out = L.call('try_worker', more(m, k, text)); assert 'Done so.' in out and machine.split()[0] in out and 'grade' not in out.lower() and 'reward' not in out.lower(), (m, out)
            p = S[-1].seen[0]; assert ('MARK' in p) == bool(text) and ('work on the request above' in p) == (not text) and (p.count('<tool_response>') > 0) == (m == 'forward'), m
        assert 'answer_grade' in (d / 'a/graded.jsonl').read_text(); assert len((d / 'a/graded.jsonl').read_text().split('\n')) == 5 and 'grade' not in (d / 'a/tries.jsonl').read_text()
        L.n['try_worker'] = 3; assert 'None left' in L.call('try_worker', more('forward')); assert 'Not done' in L.call('turn', dict(number=99)) and 'Not done' in L.call('look', dict(x=1)) and L.n['look'] == 2
        M = lab.Lab(d / 'a', 'case-4'); assert M.n['look'] == 3 or M.n['look'] == 2, M.n   # back after a cut: used is used
        L.t0 -= 10000; assert 'used up' in L.call('look', dict(after_turn=0, command='ls')); assert 'Kept' in L.call('record', dict(state='uncertain')) and 'closed' in L.call('turn', dict(number=1)) and (d / 'a/record.json').exists()
        G = lab.Lab(d / 'g', 'case-8'); T = Said(talk('It is finished.')); G.gpu = lambda f: (f(T), 0, 0); out = G.call('try_worker', more('forward', 0, 'Is it finished?')); g = json.loads((d / 'g/graded.jsonl').read_text()); assert 'It is finished.' in out and 'PASSED' not in out and g['grade'] == 1, (out[-500:], g)
        t = lab.transcript(lab.CASES['case-8'], False); assert 'had not given an answer' in t and 'PASSED' not in t; print('long transcript', len(t), 'others', [len(lab.transcript(x, x['kind'] == 'short')) for x in lab.CASES.values()])
    finally: subprocess.run(['chmod', '-R', 'u+rwX', str(d)])
print('ok')
