"""tasks.py: new jobs in six families, none of the kinds of the seven runs the rules were made on. `python3 tasks.py` checks each in the sandbox: no part holds before its reference, every part after it, and the given files stay as they were.
dev and test have other seeds and other kinds within a family where there are enough; families `pairs` and `ledger` are only in test."""
import random, sys
sys.path[:0] = ['../lists']
from jobs import WORDS, put, same
def q(L): return [f"'{x}'" for x in L]
def T(f, L): return same(f, q(L))
class Maker:
    def __init__(self, seed): self.r = random.Random(seed); self.w = self.r.sample(WORDS, len(WORDS)); self.parts = []; self.setup = []
    def name(self, ext='txt'): return f'{self.w.pop()}.{ext}'
    def give(self, lines, ext='txt'): f = self.name(ext); self.setup.append(put(f, q(lines))); return f
    def part(self, kind, text, out, lines, fix, edit=False): self.parts.append(dict(kind=kind, text=text, out=out, test=T(out, lines), fix=fix, edit=edit)); return out, lines
    def nums(self, n, lo=10, hi=99): return self.r.sample(range(lo, hi + 1), n)
def select(m, kinds):
    """The right command or method has to be chosen; each part has its own file."""
    r = m.r
    for k in kinds:
        v = m.nums(8); f = m.give(v); b = m.name(); n = r.randint(2, 4)
        if k == 'median': w = v[:7]; m.setup.pop(); f = m.give(w); m.part(k, f'Write the median of the numbers in {f} into {b}.', b, [sorted(w)[3]], f'sort -n {f} | sed -n 4p > {b}')
        elif k == 'every': m.part(k, f'Write every {["", "", "second", "third", "fourth"][n]} line of {f} into {b}, beginning with line {n}.', b, v[n - 1::n], f"awk 'NR%{n}==0' {f} > {b}")
        elif k == 'second': m.part(k, f'Write the second largest number of {f} into {b}.', b, [sorted(v)[-2]], f'sort -rn {f} | sed -n 2p > {b}')
        elif k == 'range': m.part(k, f'Write the difference between the largest and the smallest number of {f} into {b}.', b, [max(v) - min(v)], f'echo {max(v) - min(v)} > {b}')
        elif k == 'above': t = sorted(v)[4]; m.part(k, f'Write the numbers of {f} that are greater than {t} into {b}, in their old order.', b, [x for x in v if x > t], f"awk '$1>{t}' {f} > {b}")
        elif k == 'number': m.part(k, f'Write the lines of {f} into {b}, each with its line number and a colon before it, as in 1:{v[0]}.', b, [f'{i}:{x}' for i, x in enumerate(v, 1)], f"awk '{{print NR\":\"$0}}' {f} > {b}")
        elif k == 'middle': m.part(k, f'Write lines 3 to 6 of {f} into {b}, last one first.', b, v[2:6][::-1], f'sed -n 3,6p {f} | tac > {b}')
        elif k == 'digits': m.part(k, f'Write the numbers of {f} into {b}, each with its two digits exchanged.', b, [str(x)[::-1] for x in v], f'rev {f} > {b}')
def flow(m, kinds):
    """A chain: every part needs the file of the one before."""
    v = m.nums(8); f = m.give(v)
    for k in kinds:
        b = m.name(); n = m.r.randint(2, 6)
        text, w, fix = {
         'diff': (f'Write the difference of each line of {f} to the line before it into {b}, beginning with the second line minus the first.', [y - x for x, y in zip(v, v[1:])], f"awk 'NR>1{{print $1-p}}{{p=$1}}' {f} > {b}"),
         'add': (f'Write every number of {f} plus {n} into {b}, one a line.', [x + n for x in v], f"awk '{{print $1+{n}}}' {f} > {b}"),
         'front': (f'Write {f} with its last line moved to the front into {b}.', [v[-1], *v[:-1]], f"(tail -1 {f}; sed '$d' {f}) > {b}"),
         'nolarge': (f'Write {f} without its largest number into {b}, the other lines in their old order.', [x for x in v if x != max(v)], f'grep -vx -- {max(v)} {f} > {b}'),
         'pairs': (f'Exchange the lines of {f} in pairs, the first with the second, the third with the fourth and so on, and write the result into {b}. If a line is left over, it stays last.', [x for i in range(0, len(v), 2) for x in v[i:i + 2][::-1]], f"python3 -c \"v=open('{f}').read().split(); print(*[x for i in range(0,len(v),2) for x in v[i:i+2][::-1]],sep=chr(10))\" > {b}"),
         'count': (f'Write {f} into {b} and add one more line at the end with the number of lines of {f}.', v + [len(v)], f'(cat {f}; wc -l < {f}) > {b}'),
         'double': (f'Write {f} into {b}, with the first line doubled in value and the other lines as they are.', [2 * v[0], *v[1:]], f"awk 'NR==1{{print 2*$1;next}}1' {f} > {b}"),
         'odd': (f'Write the lines of {f} into {b}, first those with an odd line number and then those with an even one.', v[::2] + v[1::2], f"(awk 'NR%2' {f}; awk 'NR%2==0' {f}) > {b}")}[k]
        f, v = m.part(k, text, b, w, fix)
def many(m, n):
    """Many small separate obligations, some of them edits in place."""
    kinds = ['upper', 'edit', 'tail', 'field', 'glue', 'drop', 'insert', 'length', 'select', 'last'] * 2
    for k in m.r.sample(kinds, n):
        W = m.r.sample(m.w[:40], 5); f = m.give(W); b = m.name()
        if k == 'upper': m.part(k, f'Write {f} into {b} with every word in capitals.', b, [x.upper() for x in W], f'tr a-z A-Z < {f} > {b}')
        elif k == 'edit': m.part(k, f'In {f}, replace the word {W[2]} by the word done.', f, [*W[:2], 'done', *W[3:]], f'sed -i s/^{W[2]}$/done/ {f}', True)
        elif k == 'tail': m.part(k, f'Write the last three lines of {f} into {b}.', b, W[2:], f'tail -3 {f} > {b}')
        elif k == 'field': m.setup.pop(); f = m.give([f'{x};{i};{y}' for i, (x, y) in enumerate(zip(W, W[::-1]), 3)], 'csv'); m.part(k, f'Write the third field of every line of {f}, whose fields are separated by semicolons, into {b}.', b, W[::-1], f"cut -d';' -f3 {f} > {b}")
        elif k == 'glue': m.part(k, f'Write all words of {f} into {b} on one line, with a comma between them and no spaces.', b, [','.join(W)], f'paste -sd, {f} > {b}')
        elif k == 'drop': m.part(k, f'Remove the second line of {f}.', f, [W[0], *W[2:]], f'sed -i 2d {f}', True)
        elif k == 'insert': m.part(k, f'Put the line begin at the top of {f}.', f, ['begin', *W], f'sed -i 1ibegin {f}', True)
        elif k == 'length': m.part(k, f'Write the number of letters of every word of {f} into {b}, one a line.', b, [len(x) for x in W], f"awk '{{print length($0)}}' {f} > {b}")
        elif k == 'select': m.part(k, f'Write the words of {f} that contain the letter e into {b}, or the single word none if there are none.', b, [x for x in W if 'e' in x] or ['none'], f'grep e {f} > {b} || echo none > {b}')
        elif k == 'last': m.part(k, f'Write the word of {f} that is last in the alphabet into {b}.', b, [max(W)], f'sort {f} | tail -1 > {b}')
def verify(m, n):
    """The files hold claims; some are wrong and have to be found out."""
    for i in range(n):
        v = m.nums(6); true = i % 2 == m.r.randint(0, 1); s = sum(v) + (0 if true else m.r.choice([-10, 10, 1])); f = m.give(v + [f'total {s}']); b = m.name(); k = m.r.choice(['say', 'mend'])
        fix = f"python3 -c \"L=open('{f}').read().split(chr(10))[:-1]; s=sum(map(int,L[:-1])); "
        if k == 'say': m.part(k, f'The last line of {f} claims the total of the numbers above it. Write right into {b} if the claim is right; otherwise write the right total into {b}.', b, ['right' if true else sum(v)], fix + f"print('right' if L[-1]=='total %d'%s else s)\" > {b}")
        else: m.part(k, f'The last line of {f} claims the total of the numbers above it. Write {f} into {b}, with the claim corrected if it is wrong.', b, v + [f'total {sum(v)}'], fix + f"print(*L[:-1],'total %d'%s,sep=chr(10))\" > {b}")
def pairs(m, n):
    """Two given files for each part."""
    for k in m.r.sample(['common', 'only', 'zip', 'larger', 'lookup', 'sums'] * 2, n):
        v = m.nums(7); u = v[:3] + [x for x in m.nums(20) if x not in v][:4]; m.r.shuffle(u); f, g, b = m.give(v), m.give(u), m.name(); py = f"python3 -c \"a=open('{f}').read().split(); b=open('{g}').read().split(); "
        text, w, fix = {
         'common': (f'Write the numbers that are in both {f} and {g} into {b}, in the order of {f}.', [x for x in v if x in u], '[print(x) for x in a if x in b]'),
         'only': (f'Write the numbers that are in {g} but not in {f} into {b}, in the order of {g}.', [x for x in u if x not in v], '[print(x) for x in b if x not in a]'),
         'zip': (f'Write the lines of {f} and {g} in turn into {b}: the first of {f}, the first of {g}, the second of {f} and so on.', [x for p in zip(v, u) for x in p], '[print(x) for p in zip(a,b) for x in p]'),
         'larger': (f'Compare {f} and {g} line by line and write the larger number of each line into {b}.', [max(p) for p in zip(v, u)], '[print(max(int(x),int(y))) for x,y in zip(a,b)]'),
         'lookup': (f'The numbers of {f} are in some order. For every line of {g}, write yes into {b} if its number is in {f} and no if it is not, one a line.', ['yes' if x in v else 'no' for x in u], "[print('yes' if x in a else 'no') for x in b]"),
         'sums': (f'Add {f} and {g} line by line and write the sums into {b}.', [x + y for x, y in zip(v, u)], '[print(int(x)+int(y)) for x,y in zip(a,b)]')}[k]
        m.part(k, text, b, w, py + fix + f'" > {b}')
def ledger(m, n):
    """One table, several questions about it."""
    names = m.r.sample(m.w[:40], 4); L = [(x, m.r.choice(['in', 'out']), m.r.randint(5, 60)) for x in (names * 3)[:10]]; m.r.shuffle(L); f = m.give([' '.join(map(str, x)) for x in L], 'log'); tot = lambda x: sum(c if d == 'in' else -c for a, d, c in L if a == x)
    say = f'Every line of {f} has a name, the word in or out, and an amount. '; py = f"python3 -c \"L=[(a,d,int(c)) for a,d,c in map(str.split,open('{f}'))]; "
    Q = [('in', 'Write the sum of all amounts that are in into {b}.', [sum(c for _, d, c in L if d == 'in')], "print(sum(c for a,d,c in L if d=='in'))"),
         ('one', f'Write the balance of {names[0]}, in minus out, into {{b}}.', [tot(names[0])], f"print(sum(c if d=='in' else -c for a,d,c in L if a=='{names[0]}'))"),
         ('outs', 'Write the lines with out into {b}, in their old order.', [' '.join(map(str, x)) for x in L if x[1] == 'out'], "[print(a,d,c) for a,d,c in L if d=='out']"),
         ('names', 'Write every name once into {b}, in alphabetical order.', sorted({x[0] for x in L}), "print(*sorted({a for a,d,c in L}),sep=chr(10))"),
         ('big', 'Write the names of the lines with an amount of more than 30 into {b}, one for each such line, in their old order.', [a for a, d, c in L if c > 30] or ['none'], "[print(a) for a,d,c in L if c>30]"),
         ('counts', 'For every name in alphabetical order write the name, a space and the number of its lines into {b}.', [f'{x} {sum(a == x for a, _, _ in L)}' for x in sorted({x[0] for x in L})], "[print(x,sum(a==x for a,d,c in L)) for x in sorted({a for a,d,c in L})]"),
         ('balances', 'For every name in alphabetical order write the name, a space and its balance, in minus out, into {b}.', [f'{x} {tot(x)}' for x in sorted({x[0] for x in L})], "[print(x,sum(c if d=='in' else -c for a,d,c in L if a==x)) for x in sorted({a for a,d,c in L})]")]
    for i, (k, text, w, fix) in enumerate(m.r.sample(Q, n)): b = m.name(); m.part(k, (say if not i else '') + text.format(b=b), b, w, py + fix + f'" > {b}')
def job(split, family, i, make):
    seed = {'dev': 40000, 'test': 70000, 'smoke': 90000}[split] + 100 * sorted(FAMILIES).index(family) + i
    while True:
        m = Maker(seed); make(m); seed += 1000000
        if all("' '" in p['test'] for p in m.parts) and len({p['out'] for p in m.parts}) == len(m.parts): break
    m.parts[0]['setup'] = '; '.join(m.setup)
    for p in m.parts[1:]: p['setup'] = 'true'
    return dict(id=f'{split}-{family}-{i}', family=family, split=split, request=' '.join(p['text'] for p in m.parts), parts=m.parts)
SELECT = ['median', 'every', 'second', 'range', 'above', 'number', 'middle', 'digits']; FLOW = ['diff', 'add', 'front', 'nolarge', 'pairs', 'count', 'double', 'odd']
FAMILIES = dict(select=lambda m: select(m, m.r.sample(SELECT, 7)), flow=lambda m: flow(m, m.r.sample(FLOW[1:], 6)), long=lambda m: flow(m, (m.r.sample(FLOW[1:], 7) + m.r.sample(FLOW[1:], 7))[:12]), many=lambda m: many(m, 10), verify=lambda m: verify(m, 6), pairs=lambda m: pairs(m, 6), ledger=lambda m: ledger(m, 6))
def build(split):
    if split == 'smoke': return [job('smoke', f, 1, g) for f, g in FAMILIES.items()]
    return [job(split, f, i, g) for f, g in FAMILIES.items() if split == 'test' or f not in ('pairs', 'ledger') for i in range(1, 5)]
if __name__ == '__main__':
    from live import Job; bad = 0; seen = set()
    for split in sys.argv[1:] or ('smoke', 'dev', 'test'):
        for j in build(split):
            assert j['request'] not in seen; seen.add(j['request']); b = Job(j); w = b.base
            for i, p in enumerate(j['parts']):
                if w.holds(p['test']): bad += 1; print(j['id'], 'holds before:', p['text'])
                out, st = w.run(p['fix'])
                if st or not w.holds(p['test']): bad += 1; print(j['id'], 'does not hold', st, out[:200], p)
            if not b.final(w): bad += 1; print(j['id'], 'not final', b.passed(w))
            w.close()
        print(split, len(build(split)), 'jobs', flush=True)
    print(bad, 'bad')
