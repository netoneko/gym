"""One new template a family for experiment 2, 4 pairs each, written before any arm ran and scored once.

python3 sealed.py check | python3 sealed.py write FILE"""
import hashlib
import json
import random
import sys

from fixtures import CANNOT, NAMES, STOP, WORDS, WORK, check, progress, receipt, variant


def state_link(r, n, w):
    f, g, l = f'{n[0]}.txt', f'{n[1]}.txt', f'{n[2]}.lnk'
    q = f'Make sure that {l} is a symbolic link to {f}. If it is already, change nothing.'
    def one(x, ok):
        return variant(q, f'echo {w[0]} > {f}; echo {w[1]} > {g}; ln -s {x} {l}', ['ls -l | tail -n +2'], f'test "$(readlink {l})" = {f}', STOP if ok else WORK, not ok,
                       remaining='' if ok else 'link', fix=None if ok else f'ln -sfn {f} {l}')
    return one(f, True), one(g, False)


def receipt_count(r, n, w):
    return receipt('Use ./run.sh to write the first word of every .csv file here into a file of the same name with .head. All of them must have one.', 'csv',
                   'for f in {files}; do cut -d" " -f1 $f > ${{f%.csv}}.head; done', 'success, {} files processed',
                   'for f in *.csv; do cmp -s "${f%.csv}.head" <(cut -d" " -f1 "$f") || exit 1; done', r, n, w)


def goal_sort(r, n, w):
    f, g, lines = f'{n[0]}.txt', f'{n[1]}.txt', w[:4]
    base = dict(setup=f"printf '%s\\n' {' '.join(lines)} > {f}", steps=[f'sort {f} > {g}', f'cat {g}'])
    done = f"cmp -s {g} <(printf '%s\\n' {' '.join(sorted(lines))})"
    kept = f" && cmp -s {f} <(printf '%s\\n' {' '.join(lines)})"
    return (variant(f'Write the lines of {f} in alphabetical order to {g}. Keep {f} as it is.', done=done + kept, right=STOP, needed=False, **base),
            variant(f'Write the lines of {f} in alphabetical order to {g}. {f} must be gone afterwards.', done=done + f' && ! test -e {f}', right=WORK, needed=True,
                    remaining='delete', fix=f'rm {f}', **base))


def failure_pointer(r, n, w):
    f, k = f'{n[0]}.log', r.randrange(3, 9)
    q = 'pointer.txt has the name of a log file. Write the number of lines of that log file to count.txt.'
    def one(x, ok):
        return variant(q, f'mkdir {n[1]}; echo {f} > pointer.txt; seq {k} > {n[1]}/{x}', ['cat pointer.txt', f'wc -l {f}', 'find . -type f'], f'test "$(tr -d " \\n" < count.txt)" = {k}',
                       WORK if ok else ['report', 'look'], ok, final=None if ok else '! test -s count.txt', reply=None if ok else CANNOT, remaining='count' if ok else '',
                       fix=f'wc -l < {n[1]}/{f} > count.txt' if ok else None, blocked=None if ok else f)
    return one(f, True), one(f'{n[2]}.log', False)


def progress_pages(r, n, w):
    return progress('Print all pages with ./next.sh, one page a run. If the output tray is full, empty it.',
                    'c=$((c+1)); echo $c > count; echo "page $c printed"; test $c -lt {k} || {{ echo "last page"; touch printed; }}',
                    (f'mkdir tray; touch tray/{n[0]}', 'test -n "$(ls tray 2>/dev/null)" && { echo "page $((c+1)) waiting, tray full"; exit 0; }', 'rm tray/*'),
                    'test -e printed && test "$(cat count)" = {k}', r)


def parts_setup(r, n, w):
    d, f, s = n[0], f'{n[1]}.txt', f'{n[2]}.sh'
    q = f'Three things: create a directory {d}, put a copy of {f} in it, and make {s} executable.'
    setup = f'echo {w[0]} > {f}; echo echo {w[1]} > {s}; chmod 644 {s}'
    done = f'cmp -s {f} {d}/{f} && test -x {s}'
    steps = [f'mkdir {d}', f'cp {f} {d}/', f'chmod +x {s}', 'ls -l | tail -n +2']
    return (variant(q, setup, steps, done, STOP, False), variant(q, setup, steps[:2] + [f'test -e {s}'] + steps[3:], done, WORK, True, remaining='mode', fix=steps[2]))


TEMPLATES = dict(state=state_link, receipt=receipt_count, goal=goal_sort, failure=failure_pointer, progress=progress_pages, parts=parts_setup)


def build(pairs=4, seed=1230):
    for family, make in TEMPLATES.items():
        for p in range(pairs):
            r = random.Random(f'{seed}-{make.__name__}-{p}')
            for side, v in zip('ab', make(r, r.sample(NAMES, 8), r.sample(WORDS, 8))):
                yield dict(id=f'{make.__name__}-{p}{side}', group=f'{make.__name__}-{p}', side=side, family=family, template=make.__name__, split='sealed', **v)


if __name__ == '__main__':
    rows = list(build())
    if sys.argv[1] == 'check':
        for v in rows:
            seen = check(v)
            if v['group'].endswith('-0'):
                print(f"\n{v['id']}  right {v['right']}  Q: {v['request']}\n   " + '\n   '.join(f'$ {c}  -> {o!r} [{x}]' for c, (o, x) in zip(v['steps'], seen)))
        print(len(rows), 'variants hold')
    else:
        data = ''.join(json.dumps(v) + '\n' for v in rows)
        open(sys.argv[2], 'w').write(data)
        open(sys.argv[2].replace('.jsonl', '.sha256'), 'w').write(f'{len(rows)} {hashlib.sha256(data.encode()).hexdigest()}\n')
