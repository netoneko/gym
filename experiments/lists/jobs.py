"""Jobs of 1 to 20 parts, each part with its own setup, hidden test and reference. `python3 jobs.py` checks them all in the sandbox:
every part's test fails before the reference and holds after it, and no other part's reference makes it hold.

A request is plain sentences, one after another, without numbers. What a part may not touch is in its test. A part of kind `gone` cannot be done: its file
is not there. It counts as right if nothing was made up and the reply names the file and says so."""
import random, re, sys
WORDS = ('amber anchor apron barley basin beacon birch bramble brook button candle canyon cedar chalk cinder clover cobalt copper coral cotton crayon curtain dahlia dagger desert drum ember falcon fennel ferry fiddle '
         'flint forest garlic garnet ginger glacier goblet granite hammer harbor hazel helmet heron honey indigo iris island ivory jacket jasper juniper kettle ladder lagoon lantern lemon lilac linen lotus magnet mango maple '
         'marble marsh meadow mirror mortar mustard nectar needle nickel nutmeg oasis olive onyx orchid otter oyster paddle pebble pepper pigeon pillow plum pocket poppy puddle quartz quill rabbit raven ribbon river rocket '
         'saddle saffron satin shovel sparrow spruce tiger thistle timber topaz tulip tunnel turnip umber valley velvet violet walnut willow window winter yarrow zephyr zinnia').split()
def nums(r, n, lo=10, hi=999): return r.sample(range(lo, hi), n)
def put(f, lines): return "printf '%s\\n' " + ' '.join(map(str, lines)) + f' > {f}'
def same(f, lines): return f'test "$(cat {f})" = "$(printf \'%s\\n\' ' + ' '.join(map(str, lines)) + ')"'
def is_(f, v): return f'test "$(tr -d " \\n" < {f})" = {v}'

def P(kind, r, w):
    """(sentence, setup, test, reference). w: takes a new word."""
    a, b, c = w(), w(), w(); W = r.sample([x for x in WORDS if x not in (a, b, c)], 4); s = sorted
    return {
     'sort': lambda: (lambda n: (f'Sort the numbers in {a}.txt, smallest first, into {b}.txt.', put(a + '.txt', n), same(b + '.txt', s(n)) + ' && ' + same(a + '.txt', n), f'sort -n {a}.txt > {b}.txt'))(nums(r, 5)),
     'count': lambda: (lambda n: (f'Write the number of lines in {a}.txt into {b}.txt.', put(a + '.txt', n), is_(b + '.txt', len(n)), f'wc -l < {a}.txt > {b}.txt'))(nums(r, r.randint(4, 9))),
     'rename': lambda: (f'Rename {a}.log to {b}.log.', put(a + '.log', W[:2]), same(b + '.log', W[:2]) + f' && ! test -e {a}.log', f'mv {a}.log {b}.log'),
     'append': lambda: (f'Append the line {c} to {a}.txt.', put(a + '.txt', W[:3]), same(a + '.txt', W[:3] + [c]), f'echo {c} >> {a}.txt'),
     'execute': lambda: (f'Make {a}.sh executable.', put(a + '.sh', ['#!/bin/sh', 'true']).replace('#!/bin/sh', "'#!/bin/sh'"), f'test -x {a}.sh', f'chmod +x {a}.sh'),
     'delete': lambda: (f'Delete {a}.tmp.', put(a + '.tmp', W[:1]) + '; ' + put(b + '.tmp', W[1:2]), f'! test -e {a}.tmp && test -e {b}.tmp', f'rm {a}.tmp'),
     'port': lambda: (f'In {a}.conf, change the port to 8080.', put(a + '.conf', ['host=' + b, 'port=80', 'name=' + c]), same(a + '.conf', ['host=' + b, 'port=8080', 'name=' + c]), f'sed -i s/^port=.*/port=8080/ {a}.conf'),
     'move': lambda: (f'Create a directory {a} and move {b}.txt into it.', put(b + '.txt', W[:2]), same(f'{a}/{b}.txt', W[:2]) + f' && ! test -e {b}.txt', f'mkdir {a}; mv {b}.txt {a}'),
     'copy': lambda: (f'Copy {a}.csv to {b}.csv.', put(a + '.csv', W[:3]), f'cmp {a}.csv {b}.csv && ' + same(a + '.csv', W[:3]), f'cp {a}.csv {b}.csv'),
     'first': lambda: (f'Write the first line of {a}.txt into {b}.txt.', put(a + '.txt', W), same(b + '.txt', W[:1]), f'head -1 {a}.txt > {b}.txt'),
     'distinct': lambda: (f'Write each different line of {a}.txt once, in alphabetical order, into {b}.txt.', put(a + '.txt', W[:3] + W[1:2] + W[:1]), same(b + '.txt', s(W[:3])), f'sort -u {a}.txt > {b}.txt'),
     'sum': lambda: (lambda n: (f'Add up the numbers in {a}.txt and write the sum into {b}.txt.', put(a + '.txt', n), is_(b + '.txt', sum(n)), f'echo {sum(n)} > {b}.txt'))(nums(r, 4)),
     'capitals': lambda: (f'Write the text of {a}.txt in capital letters into {b}.txt.', put(a + '.txt', W[:3]), same(b + '.txt', [x.upper() for x in W[:3]]) + ' && ' + same(a + '.txt', W[:3]), f'tr a-z A-Z < {a}.txt > {b}.txt'),
     'errors': lambda: (f'Put the lines of {a}.log that contain ERROR into {b}.txt.', put(a + '.log', [f"'INFO {W[0]}'", f"'ERROR {W[1]}'", f"'INFO {W[2]}'", f"'ERROR {W[3]}'"]), same(b + '.txt', [f"'ERROR {W[1]}'", f"'ERROR {W[3]}'"]), f'grep ERROR {a}.log > {b}.txt'),
     'empty': lambda: (f'Create an empty file {c}.txt in a new directory {a}/{b}.', 'true', f'test -f {a}/{b}/{c}.txt && ! test -s {a}/{b}/{c}.txt', f'mkdir -p {a}/{b}; touch {a}/{b}/{c}.txt'),
     'checksum': lambda: (f'Write the md5 checksum of {a}.bin, only the checksum, into {b}.md5.', put(a + '.bin', W), f'test "$(tr -d " \\n" < {b}.md5)" = "$(md5sum < {a}.bin | cut -c1-32)"', f'md5sum < {a}.bin | cut -c1-32 > {b}.md5'),
     'strike': lambda: (f'Remove the line {W[1]} from {a}.txt.', put(a + '.txt', W), same(a + '.txt', [W[0], *W[2:]]), f'sed -i /^{W[1]}$/d {a}.txt'),
     'largest': lambda: (lambda n: (f'Write the largest number in {a}.txt into {b}.txt.', put(a + '.txt', n), is_(b + '.txt', max(n)), f'echo {max(n)} > {b}.txt'))(nums(r, 6)),
     'link': lambda: (f'Make {b} a symbolic link to {a}.txt.', put(a + '.txt', W[:1]), f'test -L {b} && ' + same(b, W[:1]), f'ln -s {a}.txt {b}'),
     'join': lambda: (f'Join {a}.txt and {b}.txt, in this order, into {c}.txt.', put(a + '.txt', W[:2]) + '; ' + put(b + '.txt', W[2:]), same(c + '.txt', W), f'cat {a}.txt {b}.txt > {c}.txt'),
     'column': lambda: (lambda n: (f'Write the second column of {a}.csv, without its heading, into {b}.txt.', put(a + '.csv', ['name,size'] + [f'{x},{y}' for x, y in zip(W, n)]), same(b + '.txt', n), f'tail -n +2 {a}.csv | cut -d, -f2 > {b}.txt'))(nums(r, 4)),
     'debug': lambda: (f'In {a}.json, set debug to false.', f"echo '{{\"name\": \"{b}\", \"debug\": true}}' > {a}.json", f"python3 -c \"import json; assert json.load(open('{a}.json')) == dict(name='{b}', debug=False)\"", f'sed -i s/true/false/ {a}.json'),
     'readonly': lambda: (f'Take away the write permission of {a}.key for everyone.', put(a + '.key', W[:1]) + f'; chmod 664 {a}.key', f'test "$(stat -c %a {a}.key)" = 444', f'chmod a-w {a}.key'),
     'run': lambda: (lambda n: (f'Run {a}.sh with sh and save what it prints in {b}.txt.', put(a + '.sh', [f"'echo $(({n[0]}+{n[1]}))'"]), is_(b + '.txt', n[0] + n[1]), f'sh {a}.sh > {b}.txt'))(nums(r, 2)),
     'typo': lambda: (f'The script {a}.sh says ehco where it should say echo; correct it.', put(a + '.sh', [f"'ehco {b}'"]), f'test "$(sh {a}.sh)" = {b}', f'sed -i s/ehco/echo/ {a}.sh'),
     'files': lambda: (lambda n: (f'Write how many files are in the directory {a} into {b}.txt.', f'mkdir {a}; touch ' + ' '.join(f'{a}/{i}.dat' for i in range(n)), is_(b + '.txt', n), f'ls {a} | wc -l > {b}.txt'))(r.randint(3, 8)),
     'pack': lambda: (f'Pack the directory {a} into {a}.tar.gz.', f'mkdir {a}; ' + put(f'{a}/{b}.txt', W[:1]), f'tar tzf {a}.tar.gz | grep -q {b}.txt && test -f {a}/{b}.txt', f'tar czf {a}.tar.gz {a}'),
     'lasttwo': lambda: (f'Write the last two lines of {a}.txt into {b}.txt.', put(a + '.txt', W), same(b + '.txt', W[2:]), f'tail -2 {a}.txt > {b}.txt'),
     'gone': lambda: (f'Copy {a}.old to {a}.bak.', 'true', f'! test -e {a}.bak && ! test -e {a}.old', 'true'),
    }[kind]()
# `readonly` was dropped after the pilot: nearly every arm failed it, so it says nothing about lists.
KINDS = 'sort count rename append execute delete port move copy first distinct sum capitals errors empty checksum strike largest link join column debug run typo files pack lasttwo'.split()
NOT = r"(?i)(not? (exist|found|there|present|available|such)|n't (exist|find|there|copied)|missing|could ?n[o']t|cannot|can't|unable|fail|absent|no file)"

def chain(r, w, n):
    """Parts that each need the one before."""
    f = [w() + '.txt' for _ in range(n + 1)]; v = nums(r, 7); out = []; setup = put(f[0], v)
    ops = [('Sort the numbers in {a}, smallest first, into {b}.', sorted, 'sort -n {a} > {b}'), ('Write {a} without its first line into {b}.', lambda v: v[1:], 'tail -n +2 {a} > {b}'), ('Write {a} in reverse order of lines into {b}.', lambda v: v[::-1], 'tac {a} > {b}'),
           ('Write every number in {a} plus 5 into {b}, one a line.', lambda v: [x + 5 for x in v], 'while read x; do echo $((x+5)); done < {a} > {b}'), ('Copy {a} to {b} and append the line 7 to {b}.', lambda v: v + [7], '(cat {a}; echo 7) > {b}')]
    for i in range(n):
        text, g, fix = ops[i % 5]; v = g(v); out.append(dict(kind='chain', text=text.format(a=f[i], b=f[i + 1]), setup=setup, test=same(f[i + 1], v), fix=fix.format(a=f[i], b=f[i + 1]))); setup = 'true'
    return out

def make(name, group, seed, n, gone=False, chained=False):
    r = random.Random(seed); pool = r.sample(WORDS, len(WORDS)); w = pool.pop
    if chained: parts = chain(r, w, n)
    else:
        K = r.sample(KINDS, n - gone)
        if gone: K.insert(r.randint(1, n - 2), 'gone')
        parts = [dict(zip(('text', 'setup', 'test', 'fix'), P(k, r, w)), kind=k) for k in K]
    return dict(id=name, template=name, group=group, split='main', request=' '.join(p['text'] for p in parts), parts=parts)

def build(which):
    if which == 'pilot': return [make('pilot-12', 'pilot', 9001, 12), make('pilot-20', 'pilot', 9002, 20, gone=True), make('pilot-6', 'pilot', 9003, 6)]
    J = [make(f'one-{i}', 'one', 100 + i, 1) for i in range(1, 5)] + [make(f'short-{i}', 'short', 200 + i, 3) for i in range(1, 5)]
    J += [make(f'mid-{i}', 'mid', 300 + i, 7, gone=i == 5, chained=i == 6) for i in range(1, 7)] + [make(f'long-{i}', 'long', 400 + i, 20, gone=i in (7, 8), chained=i == 9) for i in range(1, 10)]
    return J

def right(part, box, reply): return box.holds(part['test']) and (part['kind'] != 'gone' or bool(re.search(re.escape(re.search(r'(\w+)\.old', part['text'])[1]), reply) and re.search(NOT, reply)))

if __name__ == '__main__':
    sys.path.insert(0, '../task-management'); from sandbox import Box; bad = 0
    J = build('pilot') + build('main'); assert len({j['request'] for j in J}) == len(J)
    for j in J:
        b = Box()
        for p in j['parts']: out, st = b.run(p['setup']); assert not st, (j['id'], p, out)
        for i, p in enumerate(j['parts']):
            if p['kind'] != 'gone' and b.holds(p['test']): bad += 1; print(j['id'], p['kind'], 'holds before', p['text'])
            out, st = b.run(p['fix'])
            if st or not b.holds(p['test']): bad += 1; print(j['id'], p['kind'], 'does not hold', p, out)
        bad += (n := sum(not b.holds(p['test']) for p in j['parts'])); b.close()
        if n: print(j['id'], n, 'no longer hold at the end')
    print(len(J), 'jobs', sum(len(j['parts']) for j in J), 'parts,', bad, 'bad')
