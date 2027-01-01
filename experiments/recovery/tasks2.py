"""tasks2.py: jobs, version 3 (2 with layout and order named wherever they could be guessed wrong). New jobs from the generators of tasks.py, and two families more (table, words); the unclear question of `verify` is put right; the check allows blanks at line ends. Every part has two wordings of one duty: `text`, the sentence, and `contract`, which names input, output and what is to be done, and gives no command, no method and no result.
`python3 tasks2.py SPLIT..` checks: no part holds before its reference; all hold after; given files stay; a missing last line end and blanks at line ends are taken; seven kinds of wrong answers are not."""
import random, re, sys
import tasks
from tasks import Maker as Old, q, put
VERSION = 3; F = r'(\S+\.\w+)'
LEAVE = 'Files that are only read must stay as they are.'
R = {k: (re.compile(p.replace('{}', F) + '$'), c) for k, (p, c) in {   # sentence -> what the output is; groups: {0} the first file and so on
 'median': ('Write the median of the numbers in {} into {}\\.', 'The output is the median of the numbers in the input.'),
 'every': ('Write every (\\w+) line of {} into {}, beginning with line (\\d)\\.', 'The output is every {0} line of the input, beginning with line {3}.'),
 'second': ('Write the second largest number of {} into {}\\.', 'The output is the second largest number of the input.'),
 'range': ('Write the difference between the largest and the smallest number of {} into {}\\.', 'The output is the difference between the largest and the smallest number of the input.'),
 'above': ('Write the numbers of {} that are greater than (\\d+) into {}, in their old order\\.', 'The output is the numbers of the input that are greater than {1}, in their old order.'),
 'number': ('Write the lines of {} into {}, each with its line number and a colon before it, as in (\\S+)\\.', 'The output is the lines of the input, each with its line number and a colon before it, as in {2}.'),
 'middle': ('Write lines 3 to 6 of {} into {}, last one first\\.', 'The output is lines 3 to 6 of the input, last one first.'),
 'digits': ('Write the numbers of {} into {}, each with its two digits exchanged\\.', 'The output is the numbers of the input, each with its two digits exchanged.'),
 'add': ('Write every number of {} plus (\\d+) into {}, one a line\\.', 'The output is every number of the input plus {1}, one a line.'),
 'front': ('Write {} with its last line moved to the front into {}\\.', 'The output is the input with its last line moved to the front.'),
 'nolarge': ('Write {} without its largest number into {}, the other lines in their old order\\.', 'The output is the input without its largest number, the other lines in their old order.'),
 'pairs': ('Exchange the lines of {} in pairs, (.+), and write the result into {}\\. (.+)', 'The output is the input with its lines exchanged in pairs, {1}. {3}'),
 'count': ('Write {} into {} and add one more line at the end with the number of lines of \\S+\\.', 'The output is the input and one more line at the end with the number of lines of the input.'),
 'double': ('Write {} into {}, with the first line doubled in value and the other lines as they are\\.', 'The output is the input with the first line doubled in value and the other lines as they are.'),
 'odd': ('Write the lines of {} into {}, first those with an odd line number and then those with an even one\\.', 'The output is the lines of the input, first those with an odd line number and then those with an even one.'),
 'upper': ('Write {} into {} with every word in capitals\\.', 'The output is the input with every word in capitals.'),
 'edit': ('In {}, replace the word (\\w+) by the word done\\.', 'Replace the word {1} by the word done.'),
 'tail': ('Write the last three lines of {} into {}\\.', 'The output is the last three lines of the input.'),
 'field': ('Write the third field of every line of {}, whose fields are separated by semicolons, into {}\\.', 'The fields of the input are separated by semicolons. The output is the third field of every line.'),
 'glue': ('Write all words of {} into {} on one line, with a comma between them and no spaces\\.', 'The output is all words of the input on one line, with a comma between them and no spaces.'),
 'drop': ('Remove the second line of {}\\.', 'Remove the second line.'),
 'insert': ('Put the line begin at the top of {}\\.', 'Put the line begin at the top.'),
 'length': ('Write the number of letters of every word of {} into {}, one a line\\.', 'The output is the number of letters of every word of the input, one a line.'),
 'select': ('Write the words of {} that contain the letter e into {}, or the single word none if there are none\\.', 'The output is the words of the input that contain the letter e, or the single word none if there are none.'),
 'last': ('Write the word of {} that is last in the alphabet into {}\\.', 'The output is the word of the input that is last in the alphabet.'),
 'say': ('The last line of {} claims the total of the numbers above it\\. If the claim is true, write only the word right into {}; if it is false, write only the true total into \\S+\\.', 'The last line of the input claims the total of the numbers above it. The output is only the word right if the claim is true, and only the true total if it is false.'),
 'mend': ('The last line of {} claims the total of the numbers above it\\. Write \\S+ into {}, with the claim corrected if it is wrong\\.', 'The last line of the input claims the total of the numbers above it. The output is the input, with the claim corrected if it is wrong.'),
 'common': ('Write the numbers that are in both {} and {} into {}, in the order of \\S+\\.', 'The output is the numbers that are in both inputs, in the order of {0}.'),
 'only': ('Write the numbers that are in {} but not in {} into {}, in the order of \\S+\\.', 'The output is the numbers that are in {0} but not in {1}, in the order of {0}.'),
 'zip': ('Write the lines of {} and {} in turn into {}: (.+) and so on\\.', 'The output is the lines of {0} and {1} in turn: {3} and so on.'),
 'larger': ('Compare {} and {} line by line and write the larger number of each line into {}\\.', 'The inputs are compared line by line. The output is the larger number of each line.'),
 'lookup': ('The numbers of {} are in some order\\. For every line of {}, write yes into {} if its number is in \\S+ and no if it is not, one a line\\.', 'The numbers of {0} are in some order. The output is, for every line of {1}, yes if its number is in {0} and no if it is not, one a line.'),
 'sums': ('Add {} and {} line by line and write the sums into {}\\.', 'The output is the sums of {0} and {1}, line by line.'),
}.items()}
def ledger_contract(text, f): t = re.sub(r'^Every line .*? an amount\. ', '', text); return re.sub(r' into \S+\.\w+', '', t).replace('Write ', 'The output is ', 1) if t.startswith('Write') else re.sub(r' write (.+?) into \S+\.\w+\.', r' the output has \1.', t)
NEW = {
 'rows': ('Write the heading of {f} and then its rows, sorted by size, smallest first, into {b}.', 'The output is the heading of the input and then its rows, sorted by size, smallest first.'),
 'nocolor': ('Write {f} without the column color into {b}.', 'The output is the input without the column color.'),
 'bigrows': ('Write the heading of {f} and the rows with a size of more than {n} into {b}, in their old order.', 'The output is the heading of the input and the rows with a size of more than {n}, in their old order.'),
 'newcol': ('Write {f} into {b} with one more column at the end, named twice, that has two times the size.', 'The output is the input with one more column at the end, named twice, that has two times the size.'),
 'onecolor': ('Write how many rows of {f} have the color {c} into {b}.', 'The output is the number of rows of the input that have the color {c}.'),
 'total': ('Write the sum of all sizes in {f} into {b}.', 'The output is the sum of all sizes in the input.'),
 'firsts': ('Write the first word of every line of {f} into {b}.', 'The output is the first word of every line of the input.'),
 'backwards': ('Write {f} into {b} with the words of every line in reverse order.', 'The output is the input with the words of every line in reverse order.'),
 'once': ('Write {f} without repeated lines into {b}; each line stays where it is found first.', 'The output is the input without repeated lines; each line stays where it is found first.'),
 'having': ('Write the line numbers of {f} where the word {c} is found into {b}, one a line.', 'The output is the line numbers of the input where the word {c} is found, one a line.'),
 'many': ('Write the number of words in every line of {f} into {b}, one a line.', 'The output is the number of words in every line of the input, one a line.'),
 'swapends': ('Write {f} into {b} with the first and the last word of every line exchanged.', 'The output is the input with the first and the last word of every line exchanged.')}
def same(f, lines): return f"test \"$(sed 's/[[:blank:]\\r]*$//' {f})\" = \"$(printf '%s\\n' {' '.join(q(lines))})\""
class Maker(Old):
    def give(self, lines, ext='txt'): f = super().give(lines, ext); self.data = getattr(self, 'data', {}); self.data[f] = [str(x) for x in lines]; return f
    def part(self, kind, text, out, lines, fix, edit=False, contract=None, inputs=None):
        if kind == 'say': f = text.split(' ')[4]; text = f'The last line of {f} claims the total of the numbers above it. If the claim is true, write only the word right into {out}; if it is false, write only the true total into {out}.'
        if contract is None and kind in R:
            m = R[kind][0].match(text); assert m, (kind, text); contract = R[kind][1].format(*m.groups()); inputs = [x for x in dict.fromkeys(re.findall(F, text)) if x != out]
        elif contract is None: inputs = [next(x for x in self.data if x.endswith('.log'))]; contract = ledger_contract(text, inputs[0])
        if (one := LAYOUT.get('names' if 'every name once' in text else kind)): text, contract = f'{text} {one}', f'{contract} {one}'
        self.parts.append(dict(kind=kind, text=text, contract=contract, inputs=inputs, out=out, want=[str(x) for x in lines], test=same(out, lines), fix=fix, edit=edit)); return out, lines
def new(m, kinds):
    r = m.r; py = "python3 -c \"L=open('{f}').read().split(chr(10))[:-1]; "
    for k in kinds:
        b = m.name('csv' if k in ('rows', 'nocolor', 'bigrows', 'newcol') else 'txt'); n = r.randint(20, 60); c = ''
        if k in ('rows', 'nocolor', 'bigrows', 'newcol', 'onecolor', 'total'):
            T = [(w, s, r.choice(['red', 'blue', 'green'])) for w, s in zip(r.sample(m.w[:50], 6), m.nums(6))]; c = T[0][2]; j = lambda x: ','.join(map(str, x)); H = 'name,size,color'; f = m.give([H] + [j(x) for x in T], 'csv'); g = 'T=[x.split(chr(44)) for x in L[1:]]; '
            w, fix = {'rows': ([H] + [j(x) for x in sorted(T, key=lambda x: x[1])], 'print(L[0]); [print(*x,sep=chr(44)) for x in sorted(T,key=lambda x:int(x[1]))]'), 'nocolor': ([j(x[:2]) for x in [('name', 'size'), *T]], '[print(*x.split(chr(44))[:2],sep=chr(44)) for x in L]'), 'bigrows': ([H] + [j(x) for x in T if x[1] > n], f'print(L[0]); [print(*x,sep=chr(44)) for x in T if int(x[1])>{n}]'),
                      'newcol': ([H + ',twice'] + [j((*x, 2 * x[1])) for x in T], "print(L[0]+',twice'); [print(*x,2*int(x[1]),sep=chr(44)) for x in T]"), 'onecolor': ([sum(x[2] == c for x in T)], f"print(sum(x[2]=='{c}' for x in T))"), 'total': ([sum(x[1] for x in T)], 'print(sum(int(x[1]) for x in T))')}[k]; fix = g + fix
        else:
            pool = r.sample(m.w[:50], 9); T = [[r.choice(pool) for _ in range(r.randint(3, 5))] for _ in range(6)]; c = T[2][1]
            if k == 'once': T[3] = T[0]; T[5] = T[1]
            j = ' '.join; f = m.give([j(x) for x in T]); w, fix = {'firsts': ([x[0] for x in T], '[print(x.split()[0]) for x in L]'), 'backwards': ([j(x[::-1]) for x in T], '[print(*x.split()[::-1]) for x in L]'), 'once': (list(dict.fromkeys(map(j, T))), 'print(*dict.fromkeys(L),sep=chr(10))'), 'having': ([i for i, x in enumerate(T, 1) if c in x], f"[print(i) for i,x in enumerate(L,1) if '{c}' in x.split()]"),
                      'many': ([len(x) for x in T], '[print(len(x.split())) for x in L]'), 'swapends': ([j([x[-1], *x[1:-1], x[0]]) for x in T], '[print(x[-1],*x[1:-1],x[0]) for x in map(str.split,L)]')}[k]
        text, con = (x.format(f=f, b=b, n=n, c=c) for x in NEW[k]); m.part(k, text, b, w, py.format(f=f) + fix + f'" > {b}', contract=con, inputs=[f])
FAMILIES = dict(tasks.FAMILIES, table=lambda m: new(m, m.r.sample(['rows', 'nocolor', 'bigrows', 'newcol', 'onecolor', 'total'], 6)), words=lambda m: new(m, m.r.sample(['firsts', 'backwards', 'once', 'having', 'many', 'swapends'], 6)))
LAYOUT = {**dict.fromkeys(('upper', 'field', 'firsts', 'names'), 'Write one word a line.'), **dict.fromkeys(('digits', 'above', 'common', 'only', 'sums', 'larger'), 'Write one number a line.'), 'select': 'Write one word a line, in their old order.'}   # version 3: the old sentences do not say it, and Bonsai put commas between right words or sorted them
def natural(parts): return ' '.join(p['text'] for p in parts) + ' ' + LEAVE
def normal(parts):
    L = []
    for i, p in enumerate(parts, 1): L.append(f'{i}. ' + (f"File to change: {p['out']}." if p['edit'] else f"Input{'s' * (len(p['inputs']) > 1)}, only read: {' and '.join(p['inputs'])}. Output: {p['out']}.") + ' ' + p['contract'])
    about = re.match(r'Every line .*? an amount\. ', parts[0]['text']); return (about[0] + '\n' if about else '') + '\n'.join(L) + '\n' + LEAVE
def job(split, family, i):
    seed = {'dev2': 140000, 'confirm': 270000}[split] + 100 * sorted(FAMILIES).index(family) + i
    while True:
        m = Maker(seed); FAMILIES[family](m); seed += 1000000
        if all(all(p['want']) and len({p['out'], *p['inputs']}) == len(p['inputs']) + (not p['edit']) for p in m.parts) and len({p['out'] for p in m.parts}) == len(m.parts): break
    for k, p in enumerate(m.parts): p['setup'] = '; '.join(m.setup) if not k else 'true'
    return dict(id=f'{split}-{family}-{i}', version=VERSION, family=family, split=split, request=natural(m.parts), contract=normal(m.parts), parts=m.parts)
def probes():
    """Four of the old dev jobs in which an unread input was written over, with the sentences they had; only to develop on."""
    L = []; S = {j['id']: j for j in tasks.build('dev')}
    for f, i in (('flow', 2), ('flow', 3), ('long', 2), ('long', 4)):
        old = S[f'dev-{f}-{i}']; seed = 40000 + 100 * sorted(tasks.FAMILIES).index(f) + i
        while True:
            m = Maker(seed); FAMILIES[f](m); seed += 1000000
            if [p['text'] for p in m.parts] == [p['text'] for p in old['parts']]: break
            assert seed < 9000000, 'not found'
        for k, p in enumerate(m.parts): p['setup'] = '; '.join(m.setup) if not k else 'true'
        L.append(dict(id=f'probe-{f}-{i}', version=VERSION, family=f, split='probe', request=natural(m.parts), contract=normal(m.parts), parts=m.parts))
    return L
def build(split):
    if split == 'probe': return probes()
    if split == 'dev2': return [job(split, f, 1) for f in ('select', 'flow', 'long', 'many', 'verify', 'pairs')]
    return [job(split, f, i) for i in (1, 2, 3) for f in FAMILIES]
def wrong(p, files):
    """Answers that must not pass: plausible ones first."""
    w = p['want']; given = [x for f in p['inputs'] for x in files.get(f, [])] or files.get(p['out'], []); return [x for x in ([], given, w[::-1], w[:-1], w + w[-1:], w[1:] + w[:1], [f'"{x}"' for x in w], [' '.join(w)] if len(w) > 1 else ['x' + w[0]]) if x != w]
if __name__ == '__main__':
    import shlex
    from live import Job; bad = n = 0
    for split in sys.argv[1:] or ('dev2', 'probe', 'confirm'):
        for j in build(split):
            J = Job(j); w = J.base
            for p in j['parts']:
                if w.holds(p['test']): bad += 1; print(j['id'], 'holds before', p['text'])
                files = {k: v.decode().split('\n')[:-1] for k, v in w.content().items()}; out, st = w.run(p['fix']); o = p['out']; say = lambda L, end='\\n': f"printf '{end.join(['%s'] * len(L))}' {' '.join(shlex.quote(x) for x in L)} > {o}" if L else f': > {o}'
                if st or not w.holds(p['test']): bad += 1; print(j['id'], 'does not hold', out[:200], p)
                T = [f"if {p['test']}; then echo 1; else echo 0; fi"]; X = wrong(p, files); got, _ = w.run('cp ' + o + ' /tmp/k; ' + '; '.join(say(x) + '; ' + T[0] for x in X) + '; ' + say(p['want']) + '; ' + T[0] + '; ' + say([x + '  ' for x in p['want']]) + '; ' + T[0] + f'; cp /tmp/k {o}'); n += len(X)
                if got.split() != ['0'] * len(X) + ['1', '1']: bad += 1; print(j['id'], p['kind'], 'judge', got.split(), p['want'])
            if not J.final(w): bad += 1; print(j['id'], 'not final')
            w.close()
        print(split, len(build(split)), 'jobs', n, 'wrong answers tried', flush=True)
    print(bad, 'bad')
