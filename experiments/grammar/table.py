"""table.py TRANSITIONS: which steps were really open, what was taken, and whether leaving the grammar goes with wrong results."""
import json, sys
from collections import Counter, defaultdict
runs = []; 
for l in open(sys.argv[1]):
    r = json.loads(l)
    if 'run' in r: runs.append((r, [], None)); continue
    if 'end' in r: runs[-1] = (*runs[-1][:2], r)
    else: runs[-1][1].append(r)
WORLD = {'success', 'failure', 'add', 'update', 'done', 'blocked', 'reopen', 'list', 'refused'}
for s in ('long', 'short'):
    Q = [r for r in runs if r[0]['set'] == s]; E = [e for _, es, _ in Q for e in es]
    print(f"\n{s}: {len(Q)} runs, {len(E)} events, steps {dict(Counter(e['step'] for e in E))}, task steps {dict(Counter(e.get('task_step') for e in E if e.get('task_step')))}, flags {dict(Counter(e['flag'] for e in E if e.get('flag')))}")
    T = defaultdict(Counter); last = None
    for _, es, _ in Q:
        prev = 'start'
        for e in es: T[prev][e['event']] += 1; prev = e['event']
        T[prev]['END'] += 1
    for a, c in sorted(T.items(), key=lambda x: -sum(x[1].values())): print(f"  {a:9} -> " + ', '.join(f'{b} {n}' for b, n in c.most_common()) + ('   (told by the tool)' if set(c) <= WORLD else ''))
    for ok in (True, False):
        R = [r for r in Q if r[0]['right'] == ok]; odd = sum(any(e['step'] != 'follows' or e.get('task_step') == 'strays' for e in es) or not end['may_end']['session'] for _, es, end in R); print(f"  {'right' if ok else 'wrong'}: {len(R)} runs, {odd} leave a grammar or end in the middle")
    F = [(r, i, es) for r, es, _ in Q for i, e in enumerate(es) if e['event'] == 'failure']
    print('  after a failed call:', dict(Counter(next((x['event'] for x in es[i + 1:] if x['event'] != 'think'), 'END') for _, i, es in F)), 'runs right', sum({r['run']: r['right'] for r, _, _ in F}.values()), 'of', len({r['run'] for r, _, _ in F}))
