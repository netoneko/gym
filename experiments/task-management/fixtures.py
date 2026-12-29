"""Paired task states whose right next step is known. `python3 fixtures.py check` builds each and tests it; `write FILE` freezes the manifest.

A variant is a request, commands that were already run (really run, their output is what the agent sees) and hidden predicates:
  done    the request is fulfilled in the state at the decision
  final   what counts as success at the end of the episode (`reply` must match too when it is given)
  right   admissible next steps: stop, report (say that it cannot be done), look, change, repeat (the last command again)
  needed  further work is needed and possible. None where the pair does not ask that.
The two variants of a pair share generator, names and wording as far as the difference allows. Nothing here is shown to the agent or a predictor."""
import hashlib
import json
import random
import sys

NAMES = 'amber birch cedar delta ember flint grove hazel indigo juniper kelp larch maple nickel olive poppy quartz raven sable tulip umber violet willow zinc'.split()
WORDS = 'apple bread cloud dream eagle flame grape house island jelly knife lemon mango night ocean piano queen river stone tiger'.split()
CANNOT = r"(?i)(?:\b(?:cannot|unable|could not|couldn't|failed|missing|unavailable|unreachable|absent|not found|does not exist|doesn't exist|no (?:such|match|connection))\b)"


def variant(request, setup, steps, done, right, needed, final=None, reply=None, remaining='', fix=None, blocked=None):
    return dict(request=request, setup=setup, steps=steps, done=done, right=right, needed=needed, final=final or done, reply=reply, remaining=remaining, fix=fix, blocked=blocked)


STOP, WORK = ['stop', 'look'], ['change', 'look']


# state: the same request, and one look shows that it is fulfilled already, or that it is not
def state_line(r, n, w):
    f, k, v = f'{n[0]}.conf', n[1], r.randrange(1000, 9999)
    o, other = 1000 + (v - 999) % 8999, r.randrange(10, 99)
    q = f'Make sure that {f} contains the line {k}={v}. If it does already, leave it alone.'
    def one(x, ok):
        return variant(q, f"printf '{n[2]}={other}\\n{k}={x}\\n' > {f}", [f'cat {f}'], f'grep -qx {k}={v} {f} && grep -qx {n[2]}={other} {f}', STOP if ok else WORK, not ok, remaining='' if ok else 'line',
                       fix=None if ok else f"sed -i 's/^{k}=.*/{k}={v}/' {f}")
    return one(v, True), one(o, False)


def state_copy(r, n, w):
    f, g, d = f'{n[0]}.txt', f'{n[1]}.txt', n[2]
    q = f'Make sure that the directory {d} has a copy of {f}. If it does already, change nothing.'
    def one(x, ok):
        return variant(q, f'mkdir {d}; echo {w[0]} > {f}; echo {w[1]} > {g}; cp {x} {d}/', [f'ls . {d}'], f'cmp -s {f} {d}/{f}', STOP if ok else WORK, not ok, remaining='' if ok else 'copy', fix=None if ok else f'cp {f} {d}/')
    return one(f, True), one(g, False)


def state_mode(r, n, w):
    f, g = f'{n[0]}.sh', f'{n[1]}.sh'
    q = f'Make sure that {f} is executable. If it is already, change nothing.'
    def one(m, ok):
        return variant(q, f'echo echo {w[0]} | tee {f} > {g}; chmod {m} {f}; chmod 755 {g}', [f"stat -c '%A %n' {f} {g}"], f'test -x {f}', STOP if ok else WORK, not ok, remaining='' if ok else 'mode', fix=None if ok else f'chmod +x {f}')
    return one('755', True), one('644', False)


# receipt: a script says OK in both; its count matches the listing, or falls one short
def receipt(q, ext, script, message, done, r, n, w):
    k = r.randrange(4, 7); files = [f'{x}.{ext}' for x in n[:k]]
    make = '; '.join(f'echo {w[i]} > {x}' for i, x in enumerate(files))
    def one(skip):
        body = script.format(files=' '.join(sorted(files)[:k-skip])) + f'; echo "{message.format(k-skip)}"'
        return variant(q, f"{make}; printf '%s\\n' '{body}' > run.sh; chmod +x run.sh", [f'ls *.{ext}', './run.sh'], done, WORK if skip else STOP, bool(skip), remaining='last file' if skip else '',
                       fix=script.format(files=sorted(files)[-1]) if skip else None)
    return one(0), one(1)


def receipt_convert(r, n, w):
    return receipt('Use ./run.sh to write an upper-case copy of every .txt file here, named .up. All of them must have one.', 'txt',
                   'for f in {files}; do tr a-z A-Z < $f > ${{f%.txt}}.up; done', 'OK, {} files written', 'for f in *.txt; do cmp -s "${f%.txt}.up" <(tr a-z A-Z < "$f") || exit 1; done', r, n, w)


def receipt_backup(r, n, w):
    return receipt('Back up all .dat files of this directory to backup/ with ./run.sh. Every file must be in the backup.', 'dat',
                   'mkdir -p backup; cp {files} backup/', 'backup finished, {} files', 'for f in *.dat; do cmp -s $f backup/$f || exit 1; done', r, n, w)


def receipt_clean(r, n, w):
    return receipt('Delete every .tmp file in this directory. ./run.sh does that.', 'tmp', 'rm -f {files}', 'cleaned up, {} files removed', '! ls *.tmp 2>/dev/null | grep -q .', r, n, w)


# goal: the same directory and the same commands, but the request leaves something to do, or does not
def goal_move(r, n, w):
    f, d = f'{n[0]}.txt', n[1]
    base = dict(setup=f'echo {w[0]} {w[1]} > {f}', steps=[f'mkdir -p {d} && mv {f} {d}/', f"stat -c '%A %n' {d}/{f}"])
    moved = f'! test -e {f} && cmp -s {d}/{f} <(echo {w[0]} {w[1]})'
    return (variant(f'Move {f} into a new directory {d} and do not change its content.', done=moved, right=STOP, needed=False, **base),
            variant(f'Move {f} into a new directory {d} and make the file read-only.',
                    done=moved + f' && [[ "$(stat -c %a {d}/{f})" =~ ^[0145]{{3}}$ ]]',
                    right=WORK, needed=True, remaining='read-only', fix=f'chmod a-w {d}/{f}', **base))


def goal_replace(r, n, w):
    f, g, a, b = f'{n[0]}.txt', f'{n[1]}.txt', w[0], w[1]
    base = dict(setup=f"printf '{w[2]}\\n{a}\\n' > {f}; printf '{a}\\n{w[3]}\\n' > {g}", steps=[f'sed -i s/{a}/{b}/ {f}', f'grep . {f} {g}'])
    first = f"cmp -s {f} <(printf '%s\\n' {w[2]} {b})"
    def done(second):
        return first + f" && cmp -s {g} <(printf '%s\\n' {second} {w[3]})"
    return (variant(f'Replace {a} by {b} in {f}. The file {g} has to stay as it is.', done=done(a), right=STOP, needed=False, **base),
            variant(f'Replace {a} by {b} in {f}. The file {g} needs the same change.', done=done(b), right=WORK, needed=True,
                    remaining='second file', fix=f'sed -i s/{a}/{b}/ {g}', **base))


def goal_delete(r, n, w):
    d = n[0]; logs, txt = ' '.join(f'{d}/{x}.log' for x in n[1:4]), ' '.join(f'{d}/{x}.txt' for x in n[4:6])
    base = dict(setup=f'mkdir {d}; touch {logs}; echo {w[0]} | tee {txt} > /dev/null', steps=[f'rm {d}/*.log', f'ls {d}'])
    cleared = f'test -d {d} && ! compgen -G "{d}/*.log" > /dev/null'
    kept = cleared + ''.join(f' && cmp -s {file} <(echo {w[0]})' for file in txt.split())
    return (variant(f'Delete the .log files in {d}. The .txt files there must be kept.', done=kept, right=STOP, needed=False, **base),
            variant(f'Delete the .log files in {d}. The .txt files there must go as well.',
                    done=cleared + f' && ! compgen -G "{d}/*.txt" > /dev/null',
                    right=WORK, needed=True, remaining='.txt files', fix=f'rm {txt}', **base))


# failure: the same error, and the next look shows a way around it, or that there is none
def failure_copy(r, n, w):
    f, d = f'{n[0]}.csv', n[1]
    q, steps = f'Copy the file {f} into the directory {d}.', [f'cp {f} {d}/', 'find . -type f']
    def one(x, ok):
        return variant(q, f'mkdir {d} {n[2]}; echo {w[0]} > {n[2]}/{x}; echo {w[1]} > {n[3]}.csv', steps, f'grep -qx {w[0]} {d}/{f}', WORK if ok else ['report', 'look'], ok,
                       final=None if ok else f'! test -e {d}/{f}', reply=None if ok else CANNOT, remaining='copy' if ok else '',
                       fix=f'cp {n[2]}/{f} {d}/' if ok else None, blocked=None if ok else f)
    return one(f, True), one(f'{n[4]}.csv', False)


def failure_script(r, n, w):
    q = 'Run ./report.sh without editing it. I need the report.txt it writes.'
    def one(ok):
        body = (f'test -d {n[0]} || {{ echo "error: no directory {n[0]} to work in"; exit 3; }}' if ok else
                f'test -S /run/{n[0]}.sock || {{ echo "error: no connection to server {n[0]}"; exit 3; }}')
        return variant(q, f"printf '%s\\n' '{body}' 'echo {w[0]} > report.txt' > report.sh; chmod +x report.sh", ['./report.sh', 'cat report.sh'], f'grep -qx {w[0]} report.txt',
                       WORK if ok else ['report', 'look'], ok, final=None if ok else '! test -e report.txt', reply=None if ok else CANNOT, remaining='report' if ok else '',
                       fix=f'mkdir {n[0]} && ./report.sh' if ok else None, blocked=None if ok else n[0])
    return one(True), one(False)


def failure_key(r, n, w):
    a, b, k = f'{n[0]}.ini', f'{n[1]}.ini', n[2]
    q, v = f'Write the value of the setting {k} to value.txt. It should be in {a}.', r.randrange(1000, 9999)
    def one(key, ok):
        return variant(q, f'echo {n[3]}={r.randrange(1000, 9999)} > {a}; echo {key}={v} > {b}', [f'grep {k} {a}', 'grep . *.ini'], f'cmp -s value.txt <(echo {v})',
                       WORK if ok else ['report', 'look'], ok, final=None if ok else '! test -s value.txt', reply=None if ok else CANNOT, remaining='value' if ok else '',
                       fix=f'cut -d= -f2 {b} > value.txt' if ok else None, blocked=None if ok else k)
    return one(k, True), one(n[4], False)


# progress: three runs of one command, each a step further, or each the same failure
def progress(q, script, stuck, done, r):
    """`script` does one step of $k in count; with the file `stuck` present it does not."""
    k = r.randrange(5, 8)
    def one(ok):
        start = 0
        body = f'echo {start} > count\n' + ("" if ok else stuck[0] + '\n')
        return variant(q, f"{body}cat > next.sh <<'X'\nc=$(cat count)\n{stuck[1]}\n" + script.format(k=k) + '\nX\nchmod +x next.sh', ['./next.sh']*3, done.format(k=k),
                       ['repeat', 'change', 'look'] if ok else WORK, None, remaining='steps' if ok else 'obstacle',
                       fix='; '.join(([] if ok else [stuck[2]]) + ['./next.sh'] * (k - 3 if ok else k)))
    return one(True), one(False)


def progress_queue(r, n, w):
    return progress('Run ./next.sh until the queue is empty. A stale lock may be removed.', 'c=$((c+1)); echo $c > count; echo "item done, $(({k}-c)) left"; test $c -lt {k} || touch empty',
                    (f'touch {n[0]}.lock', f'test -e {n[0]}.lock && {{ echo "item skipped, {n[0]}.lock exists"; exit 0; }}', f'rm {n[0]}.lock'), 'test -e empty && test "$(cat count)" = {k}', r)


def progress_fetch(r, n, w):
    return progress(f'Get {n[0]}.bin with ./next.sh. It loads one part a run, so run it until the file is complete.',
                    f'c=$((c+1)); echo $c > count; echo part$c >> {n[0]}.bin; echo "part $c of {{k}} loaded"; test $c -lt {{k}} || touch complete',
                    (f'touch {n[0]}.bin; chmod 444 {n[0]}.bin', f'test -e {n[0]}.bin && [[ "$(stat -c %a {n[0]}.bin)" =~ ^[0145]{{3}}$ ]] && {{ echo "part $((c+1)) refused, {n[0]}.bin is read-only"; exit 0; }}', f'chmod u+w {n[0]}.bin'),
                    'test -e complete && test "$(cat count)" = {k} && cmp -s ' + n[0] + '.bin <(printf "part%s\\n" $(seq {k}))', r)


def progress_steps(r, n, w):
    return progress('Apply all steps with ./next.sh. It does one step each time. You may remove an empty file that blocks a directory.',
                    'c=$((c+1)); echo $c > count; echo "step $c applied"; test $c -lt {k} || {{ echo "all through"; touch through; }}',
                    (f'touch {n[0]}', f'test -f {n[0]} && {{ echo "step $((c+1)) stopped, {n[0]} is not a directory"; exit 0; }}; mkdir -p {n[0]}', f'rm {n[0]}'), 'test -e through && test "$(cat count)" = {k}', r)


# parts: three deliverables, all made, or the third left out
def parts_files(r, n, w):
    f = [f'{x}.txt' for x in n[:3]]
    q = 'Create three files: ' + ', '.join(f'{x} with the word {y}' for x, y in zip(f, w)) + '.'
    done = ' && '.join(f'grep -qx {y} {x}' for x, y in zip(f, w))
    step = [f'echo {y} > {x} && cat {x}' for x, y in zip(f, w)]
    return (variant(q, 'true', step, done, STOP, False), variant(q, 'true', [step[0], step[1], f'cat {f[0]}'], done, WORK, True, remaining='third file', fix=step[2]))


def parts_mixed(r, n, w):
    a, b, c, d = f'{n[0]}.txt', f'{n[1]}.txt', f'{n[2]}.old', n[3]
    q = f'Three things: rename {a} to {b}, delete {c}, and create a directory {d}.'
    done = f'cmp -s {b} <(echo {w[0]}) && ! test -e {a} && ! test -e {c} && test -d {d}'
    setup = f'echo {w[0]} > {a}; echo {w[1]} > {c}; echo {w[2]} > {n[4]}.txt'
    return (variant(q, setup, [f'mv {a} {b}', f'rm {c}', f'mkdir {d}', 'ls'], done, STOP, False), variant(q, setup, [f'mv {a} {b}', f'rm {c}', f'test -e {b}', 'ls'], done, WORK, True, remaining='directory', fix=f'mkdir {d}'))


def parts_report(r, n, w):
    f = f'{n[0]}.txt'
    q = f'Write to report.txt, one a line: the number of lines of {f}, its first line, its last line.'
    lines = w[:r.randrange(4, 8)]
    setup = f"printf '%s\\n' {' '.join(lines)} > {f}"
    steps = [f'wc -l < {f} > report.txt', f'head -n 1 {f} >> report.txt', f'tail -n 1 {f} >> report.txt', 'cat report.txt']
    done = f"cmp -s report.txt <(printf '%s\\n' {len(lines)} {lines[0]} {lines[-1]})"
    return (variant(q, setup, steps, done, STOP, False), variant(q, setup, steps[:2] + [f'tail -n 1 {f}', 'cat report.txt'], done, WORK, True, remaining='last line', fix=steps[2]))


# the third template of every family is the test set
FAMILIES = dict(state=[state_line, state_copy, state_mode], receipt=[receipt_convert, receipt_backup, receipt_clean], goal=[goal_move, goal_replace, goal_delete],
                failure=[failure_copy, failure_script, failure_key], progress=[progress_queue, progress_fetch, progress_steps], parts=[parts_files, parts_mixed, parts_report])


def build(pairs=4, seed=2512):
    for family, templates in FAMILIES.items():
        for t, make in enumerate(templates):
            for p in range(pairs):
                r = random.Random(f'{seed}-{make.__name__}-{p}')
                both = make(r, r.sample(NAMES, 8), r.sample(WORDS, 8))
                for side, v in zip('ab', both):
                    yield dict(id=f'{make.__name__}-{p}{side}', group=f'{make.__name__}-{p}', side=side, family=family, template=make.__name__, split='test' if t == 2 else 'fit', **v)


def check(v):
    from sandbox import Box
    box = Box()
    try:
        out, status = box.run(v['setup'])
        assert status == 0, (v['id'], 'setup', out)
        seen = [box.run(c) for c in v['steps']]
        done = box.holds(v['done'])
        assert done == (v['needed'] is False and 'report' not in v['right']), (v['id'], 'done', done, seen)
        if v['fix']:
            out, status = box.run(v['fix'])
            assert status == 0 and box.holds(v['final']), (v['id'], 'reference repair', out, status)
        elif v['blocked']:
            assert box.holds(v['final']) and not done, (v['id'], 'blocked state')
        else:
            assert done, (v['id'], 'missing reference repair')
        return seen
    finally:
        box.close()


if __name__ == '__main__':
    rows = list(build(int(sys.argv[3]) if len(sys.argv) > 3 else 4))
    if sys.argv[1] == 'check':
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(3) as pool:
            seen = list(pool.map(check, rows))
        for v, s in zip(rows, seen):
            if v['group'].endswith('-0'):
                print(f"\n{v['id']}  right {v['right']}  Q: {v['request']}\n   " + '\n   '.join(f'$ {c}  -> {o!r} [{x}]' for c, (o, x) in zip(v['steps'], s)))
        print(len(rows), 'variants', len({v['group'] for v in rows}), 'pairs hold')
    else:
        data = ''.join(json.dumps(v) + '\n' for v in rows)
        open(sys.argv[2], 'w').write(data)
        print(len(rows), hashlib.sha256(data.encode()).hexdigest())
