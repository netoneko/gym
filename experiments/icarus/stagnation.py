"""stagnation.py: a turn that brings nothing: no line that was not seen before in this run, no file changed, no task changed. How often, how close together, and what "N such turns out of the last M" would have caught, and when. No model, only records.
Two sets: today's Icarus runs (the thresholds came from these), and the 54 errands of 30 December (they did not). The old logs do not say which files changed: there a call that writes counts as a change the first time it is made (`writes`), or never (`lines only`)."""
import json, lzma, re, sys, tarfile
from pathlib import Path
G = Path(__file__).resolve().parents[2]; META = re.compile(r'^(Exit status: .*|\[.*(lines? \d+|end of file).*\])$'); WRITE = re.compile(r'>\s*[\w./"$~]|\btee\b|open\([^)]*["\'][wax]|\.write|write_text|\bsed -i|\b(mv|cp|rm|mkdir|touch|apk add|pip install)\b|to_csv')
lines = lambda t: {l.strip() for l in t.splitlines() if l.strip() and not META.match(l.strip())}
def icarus(folder):
    """One list per path from the start to where the run ended: branches that were given up are not in it; and every turn in the order it was made."""
    T = tarfile.open(folder / 'blobs.tar.xz'); B = {Path(m.name).name: m for m in T if m.isfile()}; get = lambda h: T.extractfile(B[h]).read().decode(); seen, files, tasks, out, t, states = set(), {}, [], [], 0., {}
    R = [json.loads(l) for l in (folder / 'receipts.jsonl').read_text().splitlines()]
    for r in R:
        if r['kind'] == 'rewind': seen, files, tasks = (x for x in states[r['at']]); states[r['branch'] + ':0'] = (seen, files, tasks); continue
        if r['kind'] != 'turn': continue
        if r['state'].startswith('m:'): return None
        t += r['cost']['before'] + r['cost']['write'] + r['cost'].get('tools', 0); did = json.loads(get(r['did_blob'])); new = set().union(*[lines(c['result']) for c in did]) - seen if did else set()
        if did: out.append(dict(turn=r['state'], dull=not new and r['files'] == files and r['tasks'] == tasks, at=t))
        seen, files, tasks = seen | new, r['files'], r['tasks']; states[r['state']] = (seen, files, tasks); states.setdefault(r['state'].split(':')[0] + ':0', (set(), {}, []))
    return out
def old(path, writes):
    R = [r for r in map(json.loads, lzma.open(path, 'rt')) if r['kind'] == 'turn' and r['status'] == 200]; seen, made, out = set(), set(), []
    for n, (a, b) in enumerate(zip(R, R[1:]), 1):
        d = a['response']; d = json.loads(d) if isinstance(d, str) else d; calls = d['choices'][0]['message'].get('tool_calls') or []; M = b['request']['messages']; i = max((k for k, m in enumerate(M) if m['role'] == 'assistant'), default=-1); res = [m['content'] or '' for m in M[i + 1:] if m['role'] == 'tool']
        if not calls or not res: continue
        new = set().union(*map(lines, res)) - seen; texts = {json.dumps(c['function']) for c in calls}; w = writes and any(t not in made and (WRITE.search(t) or '"tasks"' in t) for t in texts); out.append(dict(turn=n, dull=not new and not w, at=a['t_end'] - R[0]['t_start'])); seen |= new; made |= texts
    return out
def first(turns, n, m):
    """The first turn at which n of the last m brought nothing."""
    return next(((i + 1, round(turns[i]['at'])) for i in range(len(turns)) if sum(t['dull'] for t in turns[max(0, i + 1 - m):i + 1]) >= n), None)
RULES = (2, 3), (3, 4), (3, 5), (4, 5), (4, 6), (5, 6), (5, 8), (6, 8), (8, 10)
def table(name, runs):
    good, bad = [r for r in runs if r[1] == 'right'], [r for r in runs if r[1] != 'right']; print(f'\n{name}: {len(good)} right, {len(bad)} not')
    for n, m in RULES:
        g, b = [first(t, n, m) for _, _, t in good], [first(t, n, m) for _, _, t in bad]; s = sorted(x[1] for x in b if x); left = sorted(t[-1]['at'] - x[1] for (_, _, t), x in zip(bad, b) if x); print(f'  {n} of {m}: right runs stopped {sum(map(bool, g))}/{len(g)}, others caught {sum(map(bool, b))}/{len(b)}' + (f', median second {s[len(s) // 2]}, seconds of work after it {left[len(left) // 2]:.0f}' if s else ''))
if __name__ == '__main__':
    E = G / 'evidence'; today = [(f'{p.parent.name}/{p.name}', v, icarus(p)) for p, v in [*((E / 'icarus/six' / f'{t}-1', 'right' if t != 'meeting' else 'no answer') for t in ('preferences', 'inventory', 'elapsed', 'dispatch', 'reservations', 'meeting')), *((E / 'icarus/netbsd' / f'auto-{s}', 'right' if s != 2 else 'no answer') for s in (1, 2, 3)), (E / 'elephant/1', 'no answer'), (E / 'icarus/netbsd/glm-2', 'guided, right')]]
    for name, v, t in today: print(f'{name:22} {v:14} nothing new {sum(x["dull"] for x in t):2}/{len(t):2}  2of3 {first(t, 2, 3)}  3of4 {first(t, 3, 4)}  3of5 {first(t, 3, 5)}')
    table('today, without the guided run', [r for r in today if 'guided' not in r[1]]); res = json.loads((G / 'experiments/errands/collect/results.json').read_text()); V = {x['id']: x['grade'] for x in res} if isinstance(res, list) and 'id' in res[0] else res
    for w in (True, False):
        runs = [(p.name, V[p.name[:-9]], old(p, w)) for p in sorted((E / 'errands/collect').glob('*.jsonl.xz'))]
        for what, pick in (('all', lambda n: 1), ('six local errands', lambda n: n.split('-')[1] in ('preferences', 'inventory', 'elapsed', 'meeting', 'dispatch', 'reservations')), ('six on the web', lambda n: n.split('-')[1] not in ('preferences', 'inventory', 'elapsed', 'meeting', 'dispatch', 'reservations'))): table(f'30 December, {"writes" if w else "lines only"}, {what}', [r for r in runs if pick(r[0]) and r[2]])
