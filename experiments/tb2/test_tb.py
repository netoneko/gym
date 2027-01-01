"""test_tb.py: with a made-up Bonsai in a real machine (cancel-async-tasks): after three times the same he goes back, the machine does not, the note names what stayed; a program left running goes on; a link that leads out does not lead to this side. Needs ROOT and TB2."""
import json, os, sys, tempfile, time
from pathlib import Path
import tb
class Fake:
    put = None; new = read = 0; spent = {}
    def __init__(self, *_): self.n = 0
    def tokens(self, t): Fake.last = t if 'Terminal' not in t and len(t) > 50 else getattr(Fake, 'last', ''); return [0] * (len(t) // 4)
    def ask(self, x):
        if not x.startswith('run'): return {}
        self.n += 1; C = ['echo mine > made.txt; ln -s /etc/hostname out; (while true; do date +%s%N > /tmp/b; mv /tmp/b /tmp/beat; sleep 0.1; done) > /dev/null 2>&1 &', *['ls /nowhere'] * 3, 'cat made.txt; a=$(cat /tmp/beat); sleep 0.5; [ $a != $(cat /tmp/beat) ] && echo still beating', 'true']
        if self.n > 5: return dict(stopped='answer', action='reply', calls=[], words=[1], written='done\n</think>\n\nThat is it.')
        return dict(stopped='action', action='x', words=[1], written='hm\n</think>\n\n', calls=[dict(op='bash', args=dict(command=C[self.n - 1]))])
tb.live.Socrates = Fake; os.environ['SOCRATES'] = 'none'
with tempfile.TemporaryDirectory(dir=os.environ['TB2']) as t:
    o = Path(t) / 'o'; r = tb.main(o, 'cancel-async-tasks', 1); R = [json.loads(l) for l in (o / 'receipts/receipts.jsonl').read_text().splitlines()]; B = lambda h: (o / 'receipts/blobs' / h).read_text(); note = next(B(x['note_blob']) for x in R if x['kind'] == 'rewind'); last = [json.loads(B(x['did_blob'])) for x in R if x['kind'] == 'turn'][-2][0]['result']
    assert r['end'] == 'answered' and r['reward'] == 0 and [h['strategy'] for h in r['rewinds']] == ['R2'] and r['rewinds'][0]['at'] == 'b0:1', r['rewinds']
    assert 'mine\nstill beating' in last, last
    assert 'It changed no file' in note, note   # back to after the turn that made the file
    os.system(f'chmod -R u+rwX {t}')
# What he starts, and what is left of it after its time is up, must not read the lines that are meant for the machine.
with tempfile.TemporaryDirectory(dir=os.environ['TB2']) as t:
    d = Path(t) / 'm'; d.mkdir(); m = tb.Machine('nl', d, tb.agent(d / 'agent')); call = lambda c, limit=20: m.ask(dict(name='bash', args=dict(command=c), tasks=[], limit=limit))['result']; t0 = time.time()
    assert call('read x; echo "[$x]"') == '[]\nExit status: 0' and time.time() - t0 < 5
    assert 'Exit status: 124' in call('(setsid bash -c "exec cat" <&0 > /tmp/stolen) & sleep 9', 2); assert [call(f'echo {i}') for i in range(3)] == [f'{i}\nExit status: 0' for i in range(3)] and call('cat /tmp/stolen').startswith('\nExit'); m.down(); os.system(f'chmod -R u+rwX {t}')
with tempfile.TemporaryDirectory() as t:
    (Path(t) / 'a').mkdir(); os.symlink('/etc', t + '/a/e'); os.symlink('../../../../x', t + '/a/u'); assert tb.within(t, '/a/e/hostname') == t + '/etc/hostname' and tb.within(t, '/a/u') == t + '/x', tb.within(t, '/a/u')
class M: now = {'/app/a': '1', '/app/b': '2'}
n = tb.left({'/app/a': '1', '/app/b': '3', '/app/c': '4'}, M, '/app'); assert n.endswith('/app/b, /app/c.'), n; print('ok'); print(n)
