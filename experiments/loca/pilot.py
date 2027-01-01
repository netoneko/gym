"""pilot.py OUT [list]: the twelve runs of docs/plan-loca.md, or with "list" those of docs/plan-loca-list.md, in this order; one that is there is not run again."""
import subprocess, sys
from pathlib import Path
F = ('ABTestingS2LEnv', 'SetConfCrDdlS2LEnv', 'CanvasListTestS2LEnv'); n = 0
for load in ('8k', '16k'):
    for f in F:
        for ctx in ((16384, 24576) if n % 2 == 0 else (24576, 16384)):
            o = Path(sys.argv[1]) / f'{load}-{f}-0-{ctx}-1'
            if (o / 'row.json').exists(): continue
            if o.exists(): sys.exit(f'{o} was begun and not finished: look first')
            r = subprocess.run([sys.executable, Path(__file__).with_name('run.py'), o, load, f, '0', str(ctx), '1', *sys.argv[2:]])
            if r.returncode: sys.exit(f'{o} failed')
        n += 1
print('all over')
