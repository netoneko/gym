"""look.py PHASE OUT --server URL --part K/N [--seeds ..]: does looking at each result help? Four arms, only bash, stock Bonsai; the arms differ by one sentence of the system text.

plain  no sentence more
care   asks for care and says nothing of looking: the control for "any reminder helps"
look   print each result and compare it before the next step
expect say first what the file should hold, then do the step, print it and compare
The loop, the sandbox and the grading are those of ../lists/arms.py."""
import argparse, hashlib, json, sys
from pathlib import Path
sys.path[:0] = ['../lists', '../task-management', '../atlas']
import arms, look_jobs
from episode import BASH, http
ARMS = ('plain', 'care', 'look', 'expect'); SEEDS = (21, 22, 23)
SAY = dict(plain='', care=' Work carefully on each step, take the request literally, and make sure that every step is done exactly as it was asked for.',
           look=' After each step, print the file that it made or changed and compare it with what was asked for, before you begin the next step.',
           expect=' Before each step, write down the exact lines that the file should hold afterwards. Then do the step, print the file and compare it with those lines, before you begin the next step.')
arms.start = lambda j, arm: (arms.Typed(), [dict(role='system', content=arms.BASE + SAY[arm]), dict(role='user', content=j['request'])], [BASH])
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('phase', choices=['pilot', 'main']); a.add_argument('out', type=Path); a.add_argument('--server', required=True); a.add_argument('--part', default='0/1'); a.add_argument('--seeds', type=int, nargs='*', default=SEEDS); a = a.parse_args()
    k, n = map(int, a.part.split('/')); a.out.mkdir(parents=True, exist_ok=True); p = json.loads(http('/props', server=a.server)); assert p['total_slots'] == 1 and p['model_ftype'] == 'Q2_0' and p['default_generation_settings']['n_ctx'] == arms.CONTEXT, p
    if a.phase == 'main':
        for l in open('frozen.sha256'): d, f = l.split(); assert hashlib.sha256(open(f, 'rb').read()).hexdigest() == d, f'{f} has changed'
    for i, (j, s) in enumerate([(j, s) for s in a.seeds for j in look_jobs.build(a.phase)]):
        if i % n != k: continue
        for arm in ARMS[(q := (i // n) % 4):] + ARMS[:q]:
            if (a.out / f"{j['id']}-{arm}-{s}.json").exists(): continue
            r = arms.episode(j, arm, s, a.server, a.out); g = r['grade']; print(j['id'], arm, s, r['stop'], len(r['turns']), 'turns', f"{sum(g['parts'])}/{len(g['parts'])}", f"{r['seconds']:.0f} s", flush=True)
