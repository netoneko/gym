"""Replays the journals with the states kept in different ways. python3 bench.py MODEL TRACES JOURNALS OUT [--only TEXT] [--ways a,b] [--mb N]
Every replay is a new process, so nothing is kept from one journal to the next. Finished ones are skipped."""
import argparse, glob, json, os, pathlib, subprocess, threading, time
p = argparse.ArgumentParser(); [p.add_argument(a) for a in ('model', 'traces', 'journals', 'out')]
p.add_argument('--only', default=''); p.add_argument('--ways', default='off,exact,aligned,off2'); p.add_argument('--mb', type=int, default=1024)
p.add_argument('--socrates', default='./socrates'); a = p.parse_args()
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)

def gpu():
    return sum(int(open(f).read()) for f in glob.glob('/sys/class/drm/card*/device/mem_info_*_used') if 'vis' not in f)

def one(name, way):
    to = out / f'{name}--{way}.jsonl'
    if to.exists(): return
    part = to.with_suffix('.part'); part.unlink(missing_ok=True)
    peak, over = [gpu()], threading.Event()
    def watch():
        while not over.wait(.5): peak[0] = max(peak[0], gpu())
    w = threading.Thread(target=watch); before, start = gpu(), time.time(); w.start()
    pr = subprocess.Popen([a.socrates, a.model, a.traces, '--gpu-layers', '99', '--ctx', '12288', '--no-hash', '--digest', '--reuse', way.rstrip('2'), '--reuse-mb', str(a.mb),
        '--again', f'{a.journals}/{name}.jsonl', '--journal', str(part)], stdout=subprocess.DEVNULL, stderr=open(out / 'err.txt', 'w'))
    _, status, use = os.wait4(pr.pid, 0); pr.returncode = status; over.set(); w.join()
    rows = [json.loads(l) for l in open(part)]
    if 'ended' not in rows[-1]: print('BROKEN', name, way, status, flush=True); return
    with open(part, 'a') as f: f.write(json.dumps({'bench': 1, 'journal': name, 'way': way, 'wall': time.time() - start, 'rss_kb': use.ru_maxrss, 'gpu_before': before, 'gpu_peak': peak[0]}) + '\n')
    part.rename(to); print(time.strftime('%T'), name, way, round(sum(r.get('took', 0) for r in rows), 1), 's', flush=True)

ways = a.ways.split(',')
names = sorted(f.stem for f in pathlib.Path(a.journals).glob('*.jsonl') if a.only in f.stem)
# Short ones first, so that something is known early; the order of the ways turns from journal to journal.
names.sort(key=lambda n: sum(json.loads(l)['took'] for l in open(f'{a.journals}/{n}.jsonl')))
for i, n in enumerate(names):
    for w in ways[i % len(ways):] + ways[:i % len(ways)]: one(n, w)
