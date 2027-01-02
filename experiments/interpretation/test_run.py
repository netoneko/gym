"""The stages with a scripted model, in real machines."""
import json, os, subprocess, tempfile
from pathlib import Path
import run as R
from run import sem, tb
# reading what small models write
assert R.one('VERDICT: **Accept**\nCLAUSES: none\nPRINCIPLE: none') == dict(verdict='accept', clauses='none', principle=None)
x = R.one('Verdict: reject\nClauses: the folder is missing\nPrinciple: Read where to look.'); assert x['verdict'] == 'reject' and x['principle'] == 'Read where to look.' and x['clauses'] == 'the folder is missing', x
assert R.one('I think it is fine.')['verdict'] == R.one('')['verdict'] == 'invalid' and R.one('VERDICT: unsure')['verdict'] == 'unsure'
b = lambda t, n=3: (lambda r: (r['verdict'], r.get('shown')))(R.best(t, n))
assert b('1: valid, ok\n2: invalid, no\n3: valid, ok\nBEST: 3\nPRINCIPLE: none') == ('accept', 3) and b('1: valid\n2: invalid\nBEST: 2', 2) == ('accept', 1) and b('1: invalid\n2: invalid\nBEST: 2', 2) == ('reject', None)
assert b('1: invalid\nBEST: none\nPRINCIPLE: Look.') == ('reject', None) and b('BEST: unsure') == ('unsure', None) and b('BEST: 2') == ('accept', 2) and b('BEST: 7') == ('invalid', None) and b('the first') == ('invalid', None)
assert R.others('2: In all folders.\n3: Only here.', 'x') == (['In all folders.', 'Only here.'], 0) and R.others('NONE', 'x') == ([], 0) and R.others('2: NONE\n3: none', 'x') == ([], 0) and R.others('2: The FIRST one\n3: b b.\n', 'the first one.') == (['b b.'], 1)
assert R.reading('Reading: a\nb ') == 'a b' and R.reading('') is None and R.reading('w ' * 91) is None
assert '<tools>' not in R.chat('bonsai', 's', 'u') + R.chat('lfm3', 's', 'u') and R.chat('bonsai', 's', 'u').endswith('<|im_start|>assistant\n<think>\n') and R.chat('lfm3', 's', 'u') == '<|im_start|>system\ns<|im_end|>\n<|im_start|>user\nu<|im_end|>\n<|im_start|>assistant\n<think>'
class Said:
    put, spent, new = None, {}, 0
    class p: kill = staticmethod(lambda: None)
    def __init__(self, *script): self.script, self.seen, self.seeds = list(script), [], []
    def tokens(self, t): self.seen.append(t); return [1]
    def ask(self, line):
        if line.startswith('seed '): self.seeds.append(int(line[5:]))
        if line.startswith('load '): self.item = self.script.pop(0)
        if not line.startswith('run '): return {}
        text, calls, stop = self.item; return dict(stopped=stop, action='x' if calls else '', calls=[dict(op='bash', args=dict(command=a)) for a in calls], written=text, words=[1, 2])
say = lambda t: ('t</think>' + t, [], 'answer'); act = lambda a: ('t</think><tool_call>', [a], 'action'); mark = 'echo x >> n; wc -l < n'; T, U, V = 'nl-8801', 'nl-6348', 'nl-6494'
assert R.others('**Second reading:**  \nIn all folders.\n\n**Third reading:**  \nOnly here.', 'x') == (['In all folders.', 'Only here.'], 0)
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
    d = Path(d); os.environ['LIVE'] = str(d)
    try:
        def work(which, *script, cases=(('bonsai', T),), out='o'): (d / out).mkdir(exist_ok=True); w = R.Work(d / out, which); w.s, w.cases = Said(*script), list(cases); return w
        # refused by himself, accepted by the other; then a set
        w = work('bonsai', say('Reading one.'), say('VERDICT: reject\nCLAUSES: c\nPRINCIPLE: Mind the folder.'), say('Reading new.')); w.propose1(); w.judge1(); w.revise1(); seen = '\n'.join(w.s.seen); assert w.s.seeds == [1, 11, 21] and 'Mind the folder.' in seen and 'bonsai' not in seen and 'lfm3' not in seen
        w.revise1(); w.propose1(); assert not w.s.script   # once, and never again
        w = work('lfm3', say('VERDICT: accept\nCLAUSES: none\nPRINCIPLE: none')); w.judge1(); assert w.chosen('bonsai', T, 'C') == ('Reading new.', 'revised') and w.chosen('bonsai', T, 'E') == ('Reading one.', 'accept')
        w = work('bonsai', act(mark), say('A.'), act(mark), say('B.')); w.exec1(); rows = [json.loads(l) for l in open(d / 'o/rows.jsonl')]; runs = [json.loads(l) for l in open(d / 'o/runs.jsonl')]; X = {r['arm']: r['run'] for r in rows}
        assert len(rows) == 3 and len(runs) == 2 and X['E'] == X['B'] != X['C'] and all(r['did'][0]['result'][0] == '1' and len(r['did']) == 1 and r['seed'] == 1 for r in runs), (rows, runs)   # a fresh machine for each; the same input once
        last = [t for t in w.s.seen if 'x' and t.count('<|im_start|>user') == 1 and R.NOTE in t]; assert last and all('Mind the folder' not in t and 'earlier' not in t.lower().split('note from the runtime')[1] for t in last) and w.request(T) in last[0]
        w = work('bonsai', say('2: reading ONE\n3: Reading three.')); w.propose2(); m = w.get('bonsai', T, 'more'); assert m['more'] == ['Reading three.'] and m['again'] == 1; L, o = w.set('bonsai', T); assert sorted(o) == [0, 1]
        k = o.index(1) + 1; w = work('bonsai', say(f'1: valid\n2: valid\nBEST: {k}')); w.judge2(); assert w.chosen('bonsai', T, 'D') == ('Reading three.', 'picked 2')
        w = work('lfm3', say('1: invalid\n2: invalid\nBEST: none\nPRINCIPLE: P.')); w.judge2(); w = work('bonsai', say('')); w.revise2(); assert w.chosen('bonsai', T, 'F') == ('Reading one.', 'revision not usable') and w.chosen('bonsai', T, 'N')[0] is None
        # nothing to judge; a set of one; an answer that cannot be read; unsure
        w = work('bonsai', say('way too long ' * 40), say('Only one.'), say('fine, I guess'), say('NONE'), cases=(('bonsai', U), ('bonsai', V)), out='p'); w.propose1(); w.judge1(); w.revise1(); w.propose2(); w.judge2(); assert w.chosen('bonsai', U, 'C') == (None, 'no reading') and w.chosen('bonsai', V, 'C') == ('Only one.', 'invalid') and w.chosen('bonsai', V, 'D') == ('Only one.', 'set of one: invalid')
        w = work('lfm3', say('VERDICT: unsure'), cases=(('bonsai', V),), out='p'); w.judge1(); assert w.chosen('bonsai', V, 'E') == ('Only one.', 'unsure') and not w.s.script
    finally: subprocess.run(['chmod', '-R', 'u+rwX', str(d)])
print('ok')
