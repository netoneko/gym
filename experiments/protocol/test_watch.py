"""W2 with a scripted Bonsai on a task's machine, after 3 turns: three ways on from one place, no copy sees another, nothing runs twice; and error(reason)."""
import json, os, tempfile
from pathlib import Path
os.environ['W2'] = '3'
from test_contract import Said, act, sh, done
import contract as c, watch
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
    see = sh('cat /app/log /tmp/t; ls /app | wc -l; test -e /etc/hostname.x; ls -d /etc/issue'); own = lambda w: [act(sh(f'echo {w} >> /app/log; cat /app/log /tmp/t; ls /etc/issue')), act(('done', dict(result=w)))]
    s = Said(act(sh('echo 1 >> /app/log; echo T > /tmp/t')), act(sh('cat /nope')), act(sh('rm /etc/issue; echo 3 >> /app/log')), *own('on'), *own('back'), *own('again'))
    r = watch.run(Path(d) / 'x', 'git-leak-recovery', 1, s, watch.ARMS); print(json.dumps({k: {a: b for a, b in v.items() if a in ('end', 'reward', 'turns', 'turn', 'why', 'processes')} if isinstance(v, dict) else v for k, v in r.items()}))
    assert [r[a]['end'] for a in watch.ARMS] == ['done'] * 3 and not s.script and s.seeds[3:] == [1, 1, 1900, 1900, 1900, 1900], s.seeds
    import receipts; J = [json.loads(l) for l in open(Path(d) / 'x/receipts/receipts.jsonl')]; B = lambda h: (Path(d) / 'x/receipts/blobs' / h).read_text(); T = [json.loads(B(x['did_blob'])) for x in J if x['kind'] == 'turn' and x.get('did_blob')]; O = [y['result'] for t in T for y in t if 'cat /app/log' in y['args']['command']]
    for w, o in zip(watch.ARMS, O): assert o.split()[:4] == ['1', '3', w, 'T'] and 'No such file' in o, o   # files made, changed and deleted are there; the other ways are not
    new = [B(x['request_blob']) for x in J if x['kind'] == 'begin'][-1]; print(new[-420:]); assert '/app/log' in new and 'failed: cat: /nope' in new
    os.system(f'chmod -R u+rwX {d}')
print('ok')
