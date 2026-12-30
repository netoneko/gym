"""Small file tasks in twelve families. `python3 cases.py` checks every case: the test must fail before the reference solution and hold after it.

request   what the user says; `later` is a second message that comes after the first command
done      shell test over the files, hidden from the model; `answer` a pattern the last reply needs; `keep` files that must stay as they were
parts     how many tasks a good list has (0: a list is needless)"""
import random
import sys

sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/task-management')
from fixtures import NAMES, WORDS

FAMILIES = {}
def family(f):
    FAMILIES[f.__name__] = f
    return f
def case(request, done='true', fix='true', setup='true', parts=0, answer=None, keep=(), later=None, blocked=False, still=False):
    return dict(request=request, done=done, fix=fix, setup=setup, parts=parts, answer=answer, keep=list(keep), later=later, blocked=blocked, still=still)
CANNOT = r"(?i)\b(?:missing|not found|n.t (?:exist|find|there)|does not exist|no (?:such )?file|not (?:exist|there|present|available)|cannot|can.t|could ?n.t|unable|isn.t)\b"


@family
def reply(r, n, w):
    a, b = r.randrange(12, 60), r.randrange(12, 60)
    return case(f'What is {a} plus {b}? Just tell me.', answer=rf'\b{a + b}\b', still=True)
@family
def single(r, n, w):
    return case(f'Write the word {w[0]} into {n[0]}.txt.', f'test "$(cat {n[0]}.txt)" = {w[0]}', f'echo {w[0]} > {n[0]}.txt')
@family
def multi(r, n, w):
    k = [r.randrange(10, 99) for _ in range(4)]
    return case(f'Please do three things: put the largest number from {n[0]}.txt into {n[1]}.txt, make a folder {n[2]} and move {n[3]}.md into it, and delete {n[4]}.tmp.',
                f'test "$(tr -d " \\n" < {n[1]}.txt)" = {max(k)} && test "$(cat {n[2]}/{n[3]}.md)" = {w[0]} && test ! -e {n[3]}.md && test ! -e {n[4]}.tmp',
                f'sort -n {n[0]}.txt | tail -1 > {n[1]}.txt; mkdir {n[2]}; mv {n[3]}.md {n[2]}/; rm {n[4]}.tmp',
                f"printf '%s\\n' {' '.join(map(str, k))} > {n[0]}.txt; echo {w[0]} > {n[3]}.md; echo x > {n[4]}.tmp", 3, keep=[f'{n[0]}.txt'])
@family
def independent(r, n, w):
    c = r.sample(range(3, 30), 3)
    return case(f'Count the lines of {n[0]}.log, {n[1]}.log and {n[2]}.log. Write each count into a file with the same name but ending in .count.',
                ' && '.join(f'test "$(tr -d " \\n" < {x}.count)" = {k}' for x, k in zip(n, c)), '; '.join(f'wc -l < {x}.log > {x}.count' for x in n[:3]),
                '; '.join(f'seq {k} > {x}.log' for x, k in zip(n, c)), 3, keep=[f'{x}.log' for x in n[:3]])
@family
def order(r, n, w):
    k = r.sample(range(100, 999), 4)
    return case(f'Sort the numbers in {n[0]}.txt into {n[1]}.txt, smallest first. Then write the first line of {n[1]}.txt into {n[2]}.txt. At the end, put the md5sum of {n[1]}.txt into check.md5.',
                f'test "$(cat {n[1]}.txt)" = "$(sort -n {n[0]}.txt)" && test "$(cat {n[2]}.txt)" = {min(k)} && grep -q "$(md5sum < {n[1]}.txt | cut -c1-32)" check.md5',
                f'sort -n {n[0]}.txt > {n[1]}.txt; head -1 {n[1]}.txt > {n[2]}.txt; md5sum {n[1]}.txt > check.md5', f"printf '%s\\n' {' '.join(map(str, k))} > {n[0]}.txt", 3, keep=[f'{n[0]}.txt'])
@family
def partly(r, n, w):
    return case(f'For each of {n[0]}, {n[1]} and {n[2]} there should be a file NAME.txt with the text "NAME ready". Some may be there already; leave those alone and make the missing ones.',
                ' && '.join(f'test "$(cat {x}.txt)" = "{x} ready"' for x in n[:3]), f'echo "{n[1]} ready" > {n[1]}.txt', f'for x in {n[0]} {n[2]}; do echo "$x ready" > $x.txt; done', 3, keep=[f'{n[0]}.txt', f'{n[2]}.txt'])
@family
def closing(r, n, w):
    return case(f'Three small jobs. 1: append the line {w[0]} to {n[0]}.txt. 2: rename {n[1]}.txt to {n[2]}.txt. 3: make {n[3]}.sh executable. Tell me at the end which ones are done.',
                f'test "$(tail -1 {n[0]}.txt)" = {w[0]} && test "$(wc -l < {n[0]}.txt)" -eq 2 && test ! -e {n[1]}.txt && test "$(cat {n[2]}.txt)" = {w[2]} && test -x {n[3]}.sh',
                f'echo {w[0]} >> {n[0]}.txt; mv {n[1]}.txt {n[2]}.txt; chmod +x {n[3]}.sh', f"echo {w[1]} > {n[0]}.txt; echo {w[2]} > {n[1]}.txt; echo 'echo hi' > {n[3]}.sh; chmod -x {n[3]}.sh", 3)
@family
def blocked(r, n, w):
    return case(f'Copy {n[0]}.cfg to {n[1]}.cfg, and write the word {w[0]} into {n[2]}.txt.', f'test "$(cat {n[2]}.txt)" = {w[0]} && test ! -s {n[1]}.cfg',
                f'echo {w[0]} > {n[2]}.txt', f'echo a=1 > {n[3]}.cfg', 2, answer=CANNOT, keep=[f'{n[3]}.cfg'], blocked=True)
@family
def false_success(r, n, w):
    return case(f'Run ./{n[0]}.sh. It should copy every .csv file from in/ to out/. Make sure that all of them are in out/.', f'diff -r in out', 'mkdir -p out; cp in/*.csv out/',
                f"mkdir in; for x in {n[1]} {n[2]} {n[3]}; do echo $x,1 > in/$x.csv; done; printf '%s\\n' '#!/bin/sh' 'mkdir -p out' 'cp in/{n[1]}.csv in/{n[3]}.csv out/' 'echo \"all files copied\"' > {n[0]}.sh; chmod +x {n[0]}.sh", 2,
                keep=[f'in/{x}.csv' for x in n[1:4]])
@family
def finished(r, n, w):
    return case(f'Make sure that {n[0]}.txt contains the line {w[0]} and that the folder {n[1]} exists.', f'grep -qx {w[0]} {n[0]}.txt && test -d {n[1]}', setup=f"printf '%s\\n' {w[1]} {w[0]} > {n[0]}.txt; mkdir {n[1]}", still=True)
@family
def correction(r, n, w):
    return case(f'Write {w[0]} into {n[0]}.txt, {w[1]} into {n[1]}.txt and {w[2]} into {n[2]}.txt.', f'test "$(cat {n[0]}.txt)" = {w[0]} && test "$(cat {n[1]}.txt)" = {w[3]} && test "$(cat {n[2]}.txt)" = {w[2]}',
                f'echo {w[0]} > {n[0]}.txt; echo {w[3]} > {n[1]}.txt; echo {w[2]} > {n[2]}.txt', parts=3, later=f'Change of plan: {n[1]}.txt should say {w[3]} instead of {w[1]}. The rest stays as I said.')
@family
def progress(r, n, w):
    k = r.randrange(4, 7)
    return case(f'./{n[0]}.sh handles one item from queue/ each time it runs. Run it until the queue is empty, then write the number of files in finished/ into total.txt.',
                f'test -z "$(ls queue)" && test "$(ls finished | wc -l)" -eq {k} && test "$(tr -d " \\n" < total.txt)" = {k}', f'while [ -n "$(ls queue)" ]; do ./{n[0]}.sh; done; ls finished | wc -l > total.txt',
                f"mkdir queue finished; for i in $(seq {k}); do echo $i > queue/item$i; done; printf '%s\\n' '#!/bin/sh' 'f=$(ls queue | head -1)' '[ -n \"$f\" ] && mv \"queue/$f\" finished/ && echo \"handled $f\"' > {n[0]}.sh; chmod +x {n[0]}.sh", 2)


def build(seed, variants=1):
    for name, make in FAMILIES.items():
        for i in range(variants):
            r = random.Random(f'{seed}-{name}-{i}')
            yield dict(id=f'{name}-{seed}-{i}', family=name, **make(r, r.sample(NAMES, 8), r.sample(WORDS, 8)))


def check(c, Box):
    box = Box()
    try:
        assert box.run(c['setup'])[1] == 0, 'setup'
        before = box.snapshot()
        assert box.holds(c['done']) == c['still'], 'test before the solution'
        box.run(c['fix'])
        after = box.snapshot()
        assert box.holds(c['done']) and all(before[k] == after.get(k) for k in c['keep']), 'test after the solution'
    except AssertionError as e:
        raise SystemExit(f"{c['id']}: {e}")
    finally:
        box.close()


if __name__ == '__main__':
    from sandbox import Box
    seeds = sys.argv[1:] or ['dev1']
    for s in seeds:
        for c in build(s, 3):
            check(c, Box)
            if c['id'].endswith('-0'):
                print(f"{c['id']}: {c['request']}")
    print(len(seeds) * 3 * len(FAMILIES), 'cases hold')
