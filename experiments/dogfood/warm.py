"""warm.py OUT.jsonl STOCK.jsonl: the tries of docs/plan-warm.md. warm.py read OUT.jsonl STOCK.jsonl: the tables. LAB_* as in lab.py."""
import json, os, random, sys
from pathlib import Path
from lab import Lab, HERE
ARMS = dict(cold=(0.2, 0.8), hot=(1.2, 0.8), wide=(1.2, 0.95)); STOCK = (0.7, 0.8); NAMES = ('start', 'thought 1/2')
P = [p for p in json.loads((HERE / 'places.json').read_text()) if p['name'] in NAMES]; SEEDS = range(1, 9)
class Warm(Lab):
    """A Lab whose tries choose with another temperature and top_p. The setting is part of the machine's name, so of the recipe."""
    choice = STOCK
    def set(self, choice): self.choice = choice; self.machine = f"{os.environ['LAB_MACHINE']} T {choice[0]} top_p {choice[1]}"
    def play(self, *a): self.ask(f'choice {self.choice[0]} {self.choice[1]}'); return super().play(*a)
def load(f): return [json.loads(x) for x in Path(f).read_text().splitlines()]
def key(r): return r['case'], r['turn'], r['at'], r['seed']
def again(a, b):
    """The same words, up to where the sandbox answered otherwise: `ls -la` shows the time of day."""
    if a['ids'] == b['ids']: return True, 'to the end'
    for n, (x, y) in enumerate(zip(a['turns'], b['turns'])):
        if x['written'] != y['written']: return False, f'other words in turn {n}'
        if x['commands'] != y['commands']: return True, f'until the sandbox gave another answer in turn {n}'
    return False, 'other words'
def run(out, stock):
    lab = Warm(out); place = [lab.case(p['case']).at(p['turn'], p['at']) for p in P]; old = {key(t['recipe']): t for t in load(stock)}; lab.set(STOCK)
    for i in (0, 5, 10):
        t = lab.play(place[i], 1, None, 4); same, how = again(old[P[i]['case'], P[i]['turn'], P[i]['at'], 1], t); print('stock again', P[i]['case'], P[i]['name'], same, how, flush=True)
        if not same: sys.exit('the new program gives other words')
    for seed in SEEDS:
        for x in place:
            for a in ARMS.values(): lab.set(a); x.explore([seed])
        print('seed', seed, 'done', flush=True)
    lab.close(); print('DONE')
def read(out, stock):
    at = {(p['case'], p['turn'], p['at']): p['name'] for p in P}; D = {a: {} for a in ('stock', *ARMS)}; by = {f'T {c[0]} top_p {c[1]}': a for a, c in ARMS.items()}
    for t in load(stock):
        if key(t['recipe'])[:3] in at: D['stock'][key(t['recipe'])] = t
    for t in load(out): D[next(a for s, a in by.items() if t['recipe']['machine'].endswith(s))][key(t['recipe'])] = t
    both = set.intersection(*(set(x) for x in D.values())); cases = list(dict.fromkeys(p['case'] for p in P)); print(len(both), 'places and seeds with all arms\n'); print(f'{"right of tries":32s}' + ''.join(f'{a:>12s}' for a in D))
    for c in cases:
        for n in NAMES:
            K = [k for k in both if k[0] == c and at[k[:3]] == n]
            print(f'{c + ", " + n:32s}' + ''.join(f"{sum(D[a][k]['right'] for k in K)} of {len(K)}".rjust(12) for a in D))
    for what, f in (('all, right', lambda t: t['right']), ('all, never wrote', lambda t: t['end'] != 'wrote'), ('all, unreadable call', lambda t: t['end'] == 'unreadable call')): print(f'{what:32s}' + ''.join(f'{sum(f(D[a][k]) for k in both)} of {len(both)}'.rjust(12) for a in D))
    print(f'{"different files at a place, mean":32s}' + ''.join(f"{sum(len({D[a][k]['result'] for k in both if k[:3] == q and D[a][k]['end'] == 'wrote'}) for q in at) / len(at):12.1f}" for a in D) + '\n'); r = random.Random(0)
    for a in ('wide', 'hot', 'cold'):
        d = [100 * sum(D[a][k]['right'] - D['stock'][k]['right'] for k in both if k[0] == c) / sum(k[0] == c for k in both) for c in cases if any(k[0] == c for k in both)]; B = sorted(sum(r.choices(d, k=len(d))) / len(d) for _ in range(10000)); print(f'{a} minus stock: {sum(d) / len(d):+.0f} points [{B[250]:+.0f}, {B[9749]:+.0f}]; only {a} right {sum(D[a][k]["right"] > D["stock"][k]["right"] for k in both)}, only stock {sum(D[a][k]["right"] < D["stock"][k]["right"] for k in both)}')
if __name__ == '__main__': read(*sys.argv[2:]) if sys.argv[1] == 'read' else run(*sys.argv[1:])
