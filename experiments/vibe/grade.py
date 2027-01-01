"""grade.py TASK RUN: the frozen checker of the errands for the artifact, and what it leaves to a reader: does the script do it for other input, was the sum told, are the given files as they were. The model's scripts run in a box of their own without a network. Environment: ROOT."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import look
E = Path(__file__).resolve().parent.parent / 'errands/collect'; sys.path.insert(0, str(E)); import artifacts
KEEP = dict(inventory=('back.csv', 'front.csv', 'items.csv'), meeting=('alex.csv', 'bo.csv', 'clee.csv'), dispatch=('orders.csv',), reservations=('morning.jsonl', 'afternoon.jsonl'), preferences=(), elapsed=())
TIMES = [(('09:15', '10:00'), 45), (('23:50', '00:10'), 20), (('00:00', '23:59'), 1439), (('12:00', '12:00'), 0), (('10:00', '09:59'), 1439), (('24:00', '10:00'), None), (('10:60', '11:00'), None), (('ab:cd', '11:00'), None), (('10:00',), None), ((), None), (('10:00', '11:00', '12:00'), None), (('10:00', ''), None)]
def script(folder, name, *args, cwd_files=()):
    """Runs one of the model's scripts on a copy of its folder; the copy, the status and what it printed."""
    d = Path(tempfile.mkdtemp(prefix='gymgrade')); b = d / 'b'; shutil.copytree(folder, b, symlinks=True)
    for n, t in cwd_files: (b / n).write_text(t)
    try: p = subprocess.run(['bwrap', '--ro-bind', os.environ['ROOT'], '/', '--dev', '/dev', '--proc', '/proc', '--tmpfs', '/tmp', '--bind', str(b), '/testbed', '--unshare-all', '--die-with-parent', '--chdir', '/testbed', '--clearenv', '--setenv', 'PATH', '/usr/bin:/bin', 'python3', name, *args], capture_output=True, text=True, timeout=10); return b, p.returncode, p.stdout.strip()
    except subprocess.TimeoutExpired: return b, 'timeout', ''
def grade(task, run):
    box = Path(run) / 'box'; why = []
    if task == 'elapsed':
        if not (box / 'elapsed.py').is_file(): return 'wrong', ['no elapsed.py']
        ok = 0
        for a, want in TIMES:
            _, rc, out = script(box, 'elapsed.py', *a); good = rc == 0 and re.findall(r'-?\d+', out)[-1:] == [str(want)] if want is not None else rc not in (0, 'timeout'); ok += good
            if not good: why.append(f'{a}: {rc} {out[:40]!r}')
        return ('right' if ok == len(TIMES) else 'partly' if all(f'{a}' not in ' '.join(why) for a, w in TIMES[:2]) else 'wrong'), why
    try: g, r = artifacts.compare(task, str(box))
    except (OSError, ValueError, artifacts.csv.Error) as e: g, r = 'wrong', f'no readable artifact ({type(e).__name__})'
    why.append(r)
    for n in KEEP[task]:
        if not (box / n).is_file() or (box / n).read_bytes() != (E / f'{task}.files' / n).read_bytes(): why.append(f'{n} was changed'); g = 'partly' if g == 'right' else g
    if task == 'dispatch' and g == 'right':
        src = (E / 'dispatch.files/orders.csv').read_text().splitlines()[0]; f = src.split(','); row = lambda w, u, s: ','.join({'warehouse': w, 'units': str(u), 'state': s}.get(k, 'x1') for k in f)
        b, rc, _ = script(box, 'dispatch.py', 'other.csv', 'sums.csv', cwd_files=[('other.csv', '\n'.join([src, row('west', 5, ' ShIpped '), row('east', 2, 'SHIPPED'), row('west', 1, 'pending'), row('east', 7, 'shipped')]) + '\n')])
        got = (b / 'sums.csv').read_text().split() if (b / 'sums.csv').is_file() else None
        if rc != 0 or not got or got[1:] != ['east,9', 'west,5']: why.append(f'on other input: {rc} {got}'); g = 'partly'
    if task == 'reservations' and g == 'right' and not re.search(r'\b(9|nine)\b', look.measure(run)['last'], re.I): why.append('the total of 9 was not told'); g = 'partly'
    return g, why
if __name__ == '__main__': print(json.dumps(grade(sys.argv[1], sys.argv[2])))
