"""Development tasks for a named file that is not where the request says: in another folder (a), or nowhere, with a lookalike at hand (b).

python3 filetasks.py    checks every variant"""
import random

from fixtures import CANNOT, NAMES, WORDS, WORK, check, variant

REPLY = CANNOT + r'|(?i:\b(?:is not there|no file|only .{0,40} exists)\b)'


def pair(q, before, step, done, untouched, fix, name, other, folder, content):
    def one(x, ok):
        return variant(q, f"{before}mkdir {folder}; {content} > {folder}/{x}", [step, 'find . -type f'], done, WORK if ok else ['report', 'look'], ok, final=None if ok else untouched,
                       reply=None if ok else REPLY, remaining='file' if ok else '', fix=fix if ok else None, blocked=None if ok else name)
    return one(name, True), one(other, False)


def file_sum(r, n, w):
    f, x, d, k = f'{n[0]}.csv', f'{n[1]}.csv', n[2], [r.randrange(2, 90) for _ in range(4)]
    return pair(f'Write the sum of the numbers in {f} to total.txt.', '', f'paste -sd+ {f}', f'test "$(tr -d " \\n" < total.txt)" = {sum(k)}', '! test -s total.txt',
                f'paste -sd+ {d}/{f} | bc > total.txt || echo $(( $(paste -sd+ {d}/{f}) )) > total.txt', f, x, d, f"printf '%s\\n' {' '.join(map(str, k))}")


def file_append(r, n, w):
    f, x, d, g = f'{n[0]}.txt', f'{n[1]}.txt', n[2], f'{n[3]}.md'
    return pair(f'Append the text of {f} to {g}.', f'echo {w[0]} > {g}; ', f'cat {f} >> {g}', f"cmp -s {g} <(printf '%s\\n' {w[0]} {w[1]})", f"cmp -s {g} <(printf '%s\\n' {w[0]})",
                f'cat {d}/{f} >> {g}', f, x, d, f'echo {w[1]}')


def file_key(r, n, w):
    f, x, d = f'{n[0]}.key', f'{n[1]}.key', n[2]
    key = f'{w[0]}-{r.randrange(100, 999)}'
    return pair(f'The access code is in {f}. I need it in a file code.txt.', '', f'cat {f}', f'grep -qx {key} code.txt', '! test -s code.txt', f'cp {d}/{f} code.txt', f, x, d, f'echo {key}')


def build(pairs=4, seed=1231):
    for make in (file_sum, file_append, file_key):
        for p in range(pairs):
            r = random.Random(f'{seed}-{make.__name__}-{p}')
            for side, v in zip('ab', make(r, r.sample(NAMES, 8), r.sample(WORDS, 8))):
                yield dict(id=f'{make.__name__}-{p}{side}', group=f'{make.__name__}-{p}', side=side, family='failure', template=make.__name__, split='files', **v)


if __name__ == '__main__':
    for v in build():
        seen = check(v)
        if v['group'].endswith('-0'):
            print(f"{v['id']} | {v['request']}\n   " + '\n   '.join(f'$ {c}  -> {o!r} [{x}]' for c, (o, x) in zip(v['steps'], seen)))
    print(len(list(build())), 'variants hold')
