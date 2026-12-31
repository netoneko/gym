"""Jobs for "the receipt shows the file". New ones: chains of 4 to 10 parts from twenty kinds of step, and mixed jobs. None is from ../look or ../lists.
Some steps write two files, some write a file and then change the same file; three chains begin with 300 numbers, too many for the receipt. `python3 fuse_jobs.py` checks all."""
import random, sys
sys.path[:0] = ['../look', '../lists']
import look_jobs
from jobs import WORDS, make, put, same, right
OPS = {k: (t, (lambda g: lambda v, k: (g(v, k), None))(g), f) for k, (t, g, f) in look_jobs.OPS.items()}   # (what is in b, what is in c)
one = lambda g: lambda v, k: (g(v, k), None)
OPS |= {
 'up': ('Sort the numbers in {a}, smallest first, into {b}.', one(lambda v, k: sorted(v)), 'sort -n {a} > {b}'),
 'plus': ('Add {k} to every number in {a} and write the results into {b}, one a line.', one(lambda v, k: [x + k for x in v]), 'while read x; do echo $((x+{k})); done < {a} > {b}'),
 'butfirst': ('Write {a} without its first line into {b}.', one(lambda v, k: v[1:]), "sed 1d {a} > {b}"),
 'odd': ('Write the odd numbers of {a} into {b}, in their old order.', one(lambda v, k: [x for x in v if x % 2]), 'grep "[13579]$" {a} > {b}'),
 'bottom': ('Create {b} with all the lines of {a} and then the number {k} on its last line.', one(lambda v, k: v + [k]), '(cat {a}; echo {k}) > {b}'),
 'nolarge': ('Write {a} without its largest number into {b}, the other lines in their old order.', one(lambda v, k: [x for x in v if x != max(v)]), 'm=$(sort -n {a} | tail -1); grep -vx $m {a} > {b}'),
 'parts': ('Write the first three lines of {a} into {c} and all the lines after them into {b}.', lambda v, k: (v[3:], v[:3]), 'head -3 {a} > {c}; tail -n +4 {a} > {b}'),
 'evenodd': ('Write the even numbers of {a} into {b} and its odd numbers into {c}, both in their old order.', lambda v, k: ([x for x in v if x % 2 == 0], [x for x in v if x % 2]), 'grep "[02468]$" {a} > {b}; grep "[13579]$" {a} > {c}'),
 'again': ('Copy {a} to {b}, and then remove the last line from {b}.', one(lambda v, k: v[:-1]), "sed '$d' {a} > {b}"),
 'inplace': ('Copy {a} to {b}, and then append the number {k} to {b}.', one(lambda v, k: v + [k]), '(cat {a}; echo {k}) > {b}'),
}
def chain(name, seed, n, count=9, group='chain'):
    r = random.Random(seed)
    while True:
        f = [x + '.txt' for x in r.sample(WORDS, 2 * n + 1)]; v = first = r.sample(range(10, 1000) if count > 60 else range(10, 100), count); setup = put(f[0], v); parts = []; good = True
        for i, op in enumerate(r.sample(sorted(OPS), n)):
            if len(v) < 4: good = False; break
            text, g, fix = OPS[op]; k = r.randint(2, 9); w, c = g(v, k); d = dict(a=f[i], b=f[i + 1], c=f[n + 1 + i], k=k)
            good &= w != v and len(w) >= 4 and (c is None or len(c) >= 2) and len(w) * 6 < 4500 and all(v.count(m) == 1 for m in ([min(v)] if op == 'nosmall' else [max(v)] if op == 'nolarge' else []))
            parts.append(dict(kind=op, text=text.format(**d), setup=setup, test=same(f[i + 1], w) + (' && ' + same(d['c'], c) if c else ''), fix=fix.format(**d), out=f[i + 1])); v, setup = w, 'true'
        if good: return dict(id=name, template=name, group=group, split='main', request=' '.join(p['text'] for p in parts), parts=parts, source=f[0])
LENGTHS = (4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10)
def build(which):
    if which == 'pilot': return [chain('pilot-c1', 9201, 5, group='pilot'), chain('pilot-c2', 9202, 8, group='pilot'), chain('pilot-c3', 9203, 6, group='pilot'), chain('pilot-c4', 9204, 4, 300, 'pilot'), make('pilot-m1', 'pilot', 9205, 6), make('pilot-m2', 'pilot', 9206, 12)]
    return [chain(f'c{i}', 700 + i, n) for i, n in enumerate(LENGTHS, 1)] + [chain(f'big{i}', 750 + i, n, 300, 'chain') for i, n in enumerate((4, 5, 6), 1)] + [make(f'm{i}', 'mix', 800 + i, n) for i, n in enumerate((5, 5, 8, 8, 11, 11, 14, 14), 1)]
if __name__ == '__main__':
    sys.path.insert(0, '../task-management'); from collections import Counter; from sandbox import Box; bad = 0; J = build('pilot') + build('main'); assert len({j['request'] for j in J}) == len(J)
    old = {j['request'] for w in ('pilot', 'main') for j in look_jobs.build(w)}; import jobs; old |= {j['request'] for w in ('pilot', 'main') for j in jobs.build(w)}; assert not old & {j['request'] for j in J}
    for j in J:
        b = Box()
        for p in j['parts']: out, st = b.run(p['setup']); assert not st, (j['id'], out)
        for p in j['parts']:
            if b.holds(p['test']): bad += 1; print(j['id'], 'holds before', p['text'])
            out, st = b.run(p['fix'])
            if st or not b.holds(p['test']): bad += 1; print(j['id'], 'does not hold', p['text'], out)
        bad += sum(not b.holds(p['test']) for p in j['parts']); b.close()
    print(len(J), 'jobs', sum(len(j['parts']) for j in J), 'parts,', bad, 'bad'); print(Counter(p['kind'] for j in build('main') for p in j['parts'] if j['group'] == 'chain'))
