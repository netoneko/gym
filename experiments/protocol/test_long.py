"""Version 1's steps back inside the contract, with a scripted Bonsai on a task's machine."""
import os, tempfile, sys
from pathlib import Path
from test_contract import Said, act, sh, done   # first: it counts on the short tasks' limits
import contract as c, long
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
    s = Said(act(sh('echo 1 >> /app/log')), *[act(sh('cat /nope'))] * 3, act(sh('echo 2 >> /app/log; cat /app/log')), act(done)); r = long.run(Path(d) / 'x', sys.argv[1], 1, s, 'DW1'); print({k: r[k] for k in ('end', 'reward', 'turns', 'rewinds', 'dropped')}); assert r['end'] == 'done' and len(r['rewinds']) == 1 and s.seeds[-1] == 1500, s.seeds
    os.system(f'chmod -R u+rwX {d}')
print('ok')
