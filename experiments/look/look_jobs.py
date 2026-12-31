"""Jobs for "look at the result": chains, in which each part needs the one before, and mixed jobs of parts that do not. New ones; the kinds of the
mixed parts are those of ../lists. `python3 look_jobs.py` checks every job in the sandbox as there."""
import random, sys
sys.path.insert(0, '../lists')
from jobs import WORDS, make, put, same, right
def total(v): s = 0; return [s := s + x for x in v]
OPS = {
 'down': ('Sort the numbers in {a}, largest first, into {b}.', lambda v, k: sorted(v, reverse=True), 'sort -rn {a} > {b}'),
 'butlast': ('Write {a} without its last line into {b}.', lambda v, k: v[:-1], "sed '$d' {a} > {b}"),
 'reverse': ('Write the lines of {a} from the last to the first into {b}.', lambda v, k: v[::-1], 'tac {a} > {b}'),
 'times': ('Write every number in {a} times {k} into {b}, one a line.', lambda v, k: [x * k for x in v], 'while read x; do echo $((x*{k})); done < {a} > {b}'),
 'top': ('Create {b} with the number {k} on its first line and then all the lines of {a}.', lambda v, k: [k] + v, '(echo {k}; cat {a}) > {b}'),
 'nosmall': ('Write {a} without its smallest number into {b}, the other lines in their old order.', lambda v, k: [x for x in v if x != min(v)], 'm=$(sort -n {a} | head -1); grep -vx $m {a} > {b}'),
 'even': ('Write the even numbers of {a} into {b}, in their old order.', lambda v, k: [x for x in v if x % 2 == 0], 'grep "[02468]$" {a} > {b}'),
 'swap': ('Write {a} with its first and last lines exchanged into {b}.', lambda v, k: [v[-1], *v[1:-1], v[0]], "(tail -1 {a}; sed '1d;$d' {a}; head -1 {a}) > {b}"),
 'twice': ('Write every line of {a} twice, one directly below the other, into {b}.', lambda v, k: [x for x in v for _ in 'ab'], 'sed p {a} > {b}'),
 'running': ('Write the running total of the numbers in {a} into {b}, one a line.', lambda v, k: total(v), 's=0; while read x; do s=$((s+x)); echo $s; done < {a} > {b}'),
}
def chain(name, seed, n, group='chain'):
    r = random.Random(seed)
    while True:
        f = [x + '.txt' for x in r.sample(WORDS, n + 1)]; v = r.sample(range(10, 100), 8); setup = put(f[0], v); parts = []; good = True
        for i, op in enumerate(r.sample(sorted(OPS), n)):
            text, g, fix = OPS[op]; k = r.randint(3, 9); w = g(v, k); good &= w != v and len(w) >= 4 and (op != 'nosmall' or v.count(min(v)) == 1); d = dict(a=f[i], b=f[i + 1], k=k)
            parts.append(dict(kind=op, text=text.format(**d), setup=setup, test=same(f[i + 1], w), fix=fix.format(**d), out=f[i + 1])); v, setup = w, 'true'
        if good: return dict(id=name, template=name, group=group, split='main', request=' '.join(p['text'] for p in parts), parts=parts)
def build(which):
    if which == 'pilot': return [chain('pilot-chain-1', 9101, 8, 'pilot'), chain('pilot-chain-2', 9102, 8, 'pilot'), make('pilot-mix', 'pilot', 9103, 14)]
    return [chain(f'chain-{i}', 500 + i, 8) for i in range(1, 12)] + [make(f'mix-{i}', 'mix', 600 + i, 14) for i in range(1, 4)]
if __name__ == '__main__':
    sys.path.insert(0, '../task-management'); from sandbox import Box; bad = 0; J = build('pilot') + build('main'); assert len({j['request'] for j in J}) == len(J)
    for j in J:
        b = Box()
        for p in j['parts']: out, st = b.run(p['setup']); assert not st, (j['id'], out)
        for p in j['parts']:
            if b.holds(p['test']): bad += 1; print(j['id'], 'holds before', p['text'])
            out, st = b.run(p['fix'])
            if st or not b.holds(p['test']): bad += 1; print(j['id'], 'does not hold', p, out)
        bad += sum(not b.holds(p['test']) for p in j['parts']); b.close()
    print(len(J), 'jobs', sum(len(j['parts']) for j in J), 'parts,', bad, 'bad')
