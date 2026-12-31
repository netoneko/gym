"""back.py OUT.jsonl: the tries of docs/plan-back.md, seed by seed through all places; then the check that three can be repeated. back.py read OUT.jsonl: the tables."""
import json, random, sys
from pathlib import Path
from lab import Lab, HERE
P = json.loads((HERE / 'places.json').read_text()); SEEDS = range(1, 9)
def run(out):
    lab = Lab(out); place = {}
    for seed in SEEDS:
        for i, p in enumerate(P):
            if i not in place: place[i] = lab.case(p['case']).at(p['turn'], p['at'])
            place[i].explore([seed])
        print('seed', seed, 'done', flush=True)
    for i in (0, 20, 40):
        a, = place[i].explore([1]); b = lab.play(place[i], 1, None, 4); print('repeated', P[i]['case'], P[i]['name'], 'same' if a['ids'] == b['ids'] and a['end'] == b['end'] and a['result'] == b['result'] else 'NOT THE SAME', flush=True)
    lab.close(); print('DONE')
def read(out):
    T = {}
    for t in map(json.loads, Path(out).read_text().splitlines()): r = t['recipe']; T.setdefault((r['case'], r['turn'], r['at']), []).append(t)
    names = list(dict.fromkeys(['command 1/2', 'call', 'close', 'thought 3/4', 'thought 1/2', 'thought 1/4', 'start', 'start, 1 before', 'start, 3 before'])); names = [n for n in names if any(p['name'] == n for p in P)]
    cases = list(dict.fromkeys(p['case'] for p in P)); at = {(p['case'], p['name']): T.get((p['case'], p['turn'], p['at']), []) for p in P}; share = lambda L: sum(t['right'] for t in L) / len(L)
    print(f'{"right of tries":18s}' + ''.join(f'{n:>17s}' for n in names))
    for c in cases: print(f'{c:18s}' + ''.join(f"{sum(t['right'] for t in L)} of {len(L)}".rjust(17) if (L := at.get((c, n))) else ' ' * 17 for n in names))
    print(f'{"all":18s}' + ''.join(f"{sum(t['right'] for L in X for t in L)} of {sum(map(len, X))}".rjust(17) for n in names for X in [[at.get((c, n), []) for c in cases]]))
    D = [share(at[c, 'start']) - share(at[c, 'call']) for c in cases if at[c, 'start'] and at[c, 'call']]; r = random.Random(0); B = sorted(sum(r.choices(D, k=len(D))) / len(D) for _ in range(10000))
    print(f'\nstart minus call: {100 * sum(D) / len(D):+.0f} points [{100 * B[250]:+.0f}, {100 * B[9749]:+.0f}], {len(D)} cases')
    E = {}
    for L in T.values():
        for t in L: E[t['end']] = E.get(t['end'], 0) + 1
    print('ended:', E)
if __name__ == '__main__': read(sys.argv[2]) if sys.argv[1] == 'read' else run(sys.argv[1])
