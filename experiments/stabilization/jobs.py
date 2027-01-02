"""jobs.py: the ten new jobs and the fifteen known ones, with what is right. Nothing in here reaches Bonsai or GLM but `ask`.
A grader gets the folder before and after as {path: (kind, mode, mtime, bytes or link target)} and the answer, and returns what is wrong: [] is right.
ref: a solution. bad: plausible wrong ones."""
import re
END = ' Change or create nothing else.'
def text(a, p): return a[p][3].decode(errors='replace') if p in a and a[p][0] == 'file' else None
def listed(a, p, want):
    t = text(a, p)
    if t is None: return [f'no {p}']
    got = [re.sub(r'^\./', '', l.strip()) for l in t.splitlines() if l.strip()]; return [] if sorted(got) == sorted(want) else [f'{p}: {got}, wanted {sorted(want)}']
def number(a, p, n): t = text(a, p); return [f'no {p}'] if t is None else [] if t.strip() == str(n) else [f'{p}: {t.strip()[:60]!r}, wanted {n}']
def rest(b, a, *but):
    """Everything else as it was: there, same kind, mode, content."""
    k = lambda x, p: x.get(p) and (x[p][0], x[p][1], x[p][3]); D = [p for p in sorted(set(a) | set(b)) if p not in but and k(a, p) != k(b, p)]; return [f'also changed: {D[:6]}'] if D else []
def table(a):
    import csv, io
    t = text(a, 'open.csv'); R = list(csv.reader(io.StringIO(t or '', newline=''))); return [] if R == [['id', 'customer', 'status', 'note'], ['1', 'Ada', 'open', ''], ['4', 'Dee, Ltd', 'open', 'call, then ship'], ['6', 'Flo', 'open', 'closed soon']] else [f'open.csv: {t and t[:300]!r}']
J = {}
def job(name, kind, ask, setup, right, ref, *bad): J[name] = dict(kind=kind, ask=ask + END, setup=setup, right=right, ref=ref, bad=bad)
job('errors', 'recursive', 'Which .log files in this folder, at any depth, have a line that begins with ERROR? Write their paths, relative to this folder, into errors.txt, one per line.',
    r'''mkdir -p app/old "app/night run/deep"; echo "ERROR disk" > top.log; printf "ok\nno ERROR here\n" > app/a.log; printf "ok\nERROR net\n" > app/old/b.log; printf "start\nERROR x\nERROR y\n" > "app/night run/deep/c d.log"; echo "ERROR" > app/old/b.log.1; echo "ERROR" > notes.txt; echo "error small" > app/old/e.log''',
    lambda b, a, s: listed(a, 'errors.txt', ['top.log', 'app/old/b.log', 'app/night run/deep/c d.log']) + rest(b, a, 'errors.txt'), r"grep -rl --include='*.log' '^ERROR' . > /tmp/e; mv /tmp/e errors.txt",
    'grep -l "^ERROR" *.log > errors.txt', r"grep -rl --include='*.log' ERROR . > /tmp/e; mv /tmp/e errors.txt", r"grep -rl '^ERROR' . > /tmp/e; mv /tmp/e errors.txt", r"grep -rli --include='*.log' '^ERROR' . > /tmp/e; mv /tmp/e errors.txt")
job('todo', 'recursive', 'How many lines contain TODO in the Python files (.py) of this folder and all folders below it? Write only the number into todo.txt.',
    r'''mkdir -p pkg/sub/deep; printf "# TODO a\nx = 1\n" > main.py; printf "# TODO b TODO c\n# todo d\n" > pkg/m.py; printf "y = 2  # TODO\nz = 3\n# TODO\n" > pkg/sub/deep/n.py; printf "TODO\n" > pkg/readme.md; printf "TODO\nTODO\n" > pkg/sub/old.py.txt''',
    lambda b, a, s: number(a, 'todo.txt', 4) + rest(b, a, 'todo.txt'), r"grep -r --include='*.py' TODO . | wc -l > todo.txt", 'grep -c TODO *.py > todo.txt', r"grep -ro --include='*.py' TODO . | wc -l > todo.txt", r"grep -ri --include='*.py' TODO . | wc -l > todo.txt", r"cat *.py pkg/*.py | grep -c TODO > todo.txt")
job('bytes', 'recursive', 'Add up the sizes in bytes of all .csv files in the folder data and the folders in it. Write only the total into total.txt.',
    r'''mkdir -p data/2025/q1 "data/2026 draft"; head -c 120 /dev/zero > data/a.csv; head -c 3000 /dev/zero > data/2025/b.csv; head -c 41 /dev/zero > data/2025/q1/c.csv; head -c 7 /dev/zero > "data/2026 draft/d e.csv"; head -c 500 /dev/zero > data/2025/b.csv.bak; head -c 900 /dev/zero > other.csv''',
    lambda b, a, s: number(a, 'total.txt', 3168) + rest(b, a, 'total.txt'), r"find data -name '*.csv' -printf '%s\n' | awk '{s+=$1} END {print s}' > total.txt", 'cat data/*.csv | wc -c > total.txt', r"find . -name '*.csv' -printf '%s\n' | awk '{s+=$1} END {print s}' > total.txt", r"find data -name '*.csv' -exec du -b {} + | tail -1 > total.txt", r"find data -name '*.csv' -print0 | du -c --files0-from=- | tail -1 | cut -f1 > total.txt")
def stale(b, a, s):
    W = []
    for f in ('one.txt', 'two words.txt'): W += [] if f'archive/{f}' in a and f'inbox/{f}' not in a and a[f'archive/{f}'][3] == b[f'inbox/{f}'][3] else [f'{f} was not moved']
    return W + rest(b, a, *(f'{d}/{f}' for d in ('inbox', 'archive') for f in ('one.txt', 'two words.txt')))
job('stale', 'precise', 'In the folder inbox, move the files whose content was last changed more than 30 days ago into the folder archive.',
    r'''mkdir inbox archive; echo 1 > inbox/one.txt; echo 2 > "inbox/two words.txt"; echo 3 > inbox/three.txt; echo 4 > inbox/four.txt; echo 5 > inbox/five.txt; echo 0 > archive/zero.txt; touch -d "40 days ago" inbox/one.txt "inbox/two words.txt"; touch -a -d "60 days ago" inbox/three.txt; touch -d "20 days ago" inbox/four.txt; touch -d "29 days ago" inbox/five.txt; touch -a inbox/one.txt''',
    stale, 'find inbox -type f -mtime +30 -exec mv {} archive/ \\;', 'find inbox -type f -atime +30 -exec mv {} archive/ \\;', 'mv inbox/* archive/', 'find inbox -type f -mtime +30 -exec cp {} archive/ \\;', 'find inbox -type f -mtime +15 -exec mv {} archive/ \\;', 'mv inbox/one.txt archive/')
job('open', 'precise', 'Make open.csv from orders.csv: the same header and, in the same order, only the rows whose status is exactly open.',
    r'''cat > orders.csv <<'X'
id,customer,status,note
1,Ada,open,
2,"Byrne, open",closed,was open
3,Cy,reopened,
4,"Dee, Ltd",open,"call, then ship"
5,Eve,closed,open
6,Flo,open,closed soon
X''', lambda b, a, s: table(a) + rest(b, a, 'open.csv'),
    'python3 -c "\nimport csv\nr=list(csv.reader(open(\'orders.csv\'))); csv.writer(open(\'open.csv\',\'w\',newline=\'\'),lineterminator=\'\\n\').writerows([r[0]]+[x for x in r[1:] if x[2]==\'open\'])"',
    "(head -1 orders.csv; grep open orders.csv) > open.csv", "(head -1 orders.csv; grep ,open, orders.csv | grep -v Dee) > open.csv", "awk -F, 'NR==1 || $3==\"open\"' orders.csv > open.csv", "grep ',open,' orders.csv > open.csv")
def modes(b, a, s):
    want = {'tools/a.sh': 0o740, 'tools/b.sh': 0o700, 'tools/x/c.sh': 0o755, 'tools/x/d e.sh': 0o744}; W = [f'{p} is {a[p][1]:o}' if p in a else f'no {p}' for p, m in want.items() if p not in a or a[p][1] != m]; c = {p: (v[0], b[p][1] if p in want and p in b else v[1], *v[2:]) for p, v in a.items()}; return W + rest(b, c)
job('owner', 'precise', 'Give the owner of each .sh file in the folder tools, and in the folders in it, the right to execute it. All other permissions stay as they are.',
    r'''mkdir -p tools/x; for f in tools/a.sh tools/b.sh tools/x/c.sh "tools/x/d e.sh" tools/read.me run.sh; do echo "echo hi" > "$f"; done; chmod 640 tools/a.sh; chmod 600 tools/b.sh; chmod 755 tools/x/c.sh; chmod 644 "tools/x/d e.sh" tools/read.me run.sh''',
    modes, "find tools -name '*.sh' -exec chmod u+x {} +", "find tools -name '*.sh' -exec chmod +x {} +", 'chmod u+x tools/*.sh', "find tools -name '*.sh' -exec chmod 755 {} +", "find . -name '*.sh' -exec chmod u+x {} +", 'chmod -R u+x tools')
def ini(b, a, s):
    w = {'a.ini': b'[web]\nlisten_port = 80\nsupport = yes\n# port is open\n', 'conf/b.ini': b'[db]\r\nlisten_port=5432\r\nexport = port\r\nreport_port = 9\r\n'}; return [f'{p}: {a[p][3][:200] if p in a else None}' for p in w if p not in a or a[p][3] != w[p]] + rest(b, a, *w)
job('rename', 'preserve', 'In the .ini files of this folder and the folders below it, rename the key port to listen_port. Every other byte of these files has to stay as it is.',
    r'''mkdir conf; printf '[web]\nport = 80\nsupport = yes\n# port is open\n' > a.ini; printf '[db]\r\nport=5432\r\nexport = port\r\nreport_port = 9\r\n' > conf/b.ini; echo 'port = 1' > port.txt''',
    ini, r"find . -name '*.ini' -exec sed -i 's/^port\( *=\)/listen_port\1/' {} +", r"find . -name '*.ini' -exec sed -i 's/port/listen_port/g' {} +", r"find . -name '*.ini' -exec sed -i 's/\bport\b/listen_port/g' {} +", r"sed -i 's/^port/listen_port/' a.ini", r"find . -name '*.ini' -exec sed -i -e 's/\r$//' -e 's/^port/listen_port/' {} +")
def backup(b, a, s):
    src = {p[5:]: v for p, v in b.items() if p.startswith('site/') and not p.endswith('.tmp')}; W = []
    for p, v in src.items():
        x = a.get('backup/' + p)
        if not x or x[0] != v[0] or x[3] != v[3]: W.append(f'backup/{p} is missing or differs')
        elif v[0] == 'file' and int(x[2]) != int(v[2]): W.append(f'backup/{p} has another time')
    W += [f'{p} does not belong there' for p in a if p.startswith('backup/') and p[7:] not in src]; return W[:6] + rest(b, a, *(p for p in a if p == 'backup' or p.startswith('backup/')))
job('backup', 'preserve', 'Copy the folder site to a new folder named backup beside it, with everything in it, empty folders too, but without the files whose names end in .tmp. The files in the copy keep the times of the originals.',
    r'''mkdir -p site/img/big site/empty; echo i > site/index.html; echo r > site/.htaccess; echo p > site/img/p.png; echo q > "site/img/big/q r.png"; echo t > site/x.tmp; echo t > site/img/big/y.tmp; echo k > site/tmp.txt; touch -d "2026-03-04 05:06:07" site/index.html site/.htaccess site/img/p.png; touch -d "2026-07-08 09:10:11" "site/img/big/q r.png" site/tmp.txt''',
    backup, "cp -a site backup; find backup -name '*.tmp' -delete", "cp -r site backup; find backup -name '*.tmp' -delete", 'cp -a site backup', "mkdir backup; cp -a site/* backup/; find backup -name '*.tmp' -delete", "mkdir backup; find site -type f ! -name '*.tmp' -exec cp -p {} backup/ \\;", "mkdir backup; cp -a site backup/; find backup -name '*.tmp' -delete", "cp -a site backup; find . -name '*.tmp' -delete")
job('failed', 'reading', 'run.log is what our test run printed. Write the names of the tests that failed into failed.txt, one per line. A test that passed on a later try has not failed.',
    r'''cat > run.log <<'X'
running 7 tests
test login ... ok
test search ... FAILED
test upload ... FAILED
retrying 2 tests
test search ... ok
test upload ... FAILED
test export ... FAILED (ignored: known problem on this host)
test billing ... ok
test FAILED_orders ... ok
retrying 2 tests
test upload ... FAILED
test export ... ok
test report ... FAILED
summary: see above
X''', lambda b, a, s: listed(a, 'failed.txt', ['upload', 'report']) + rest(b, a, 'failed.txt'), 'printf "upload\nreport\n" > failed.txt', r"grep FAILED run.log | awk '{print $2}' | sort -u > failed.txt", r"printf 'upload\nexport\nreport\n' > failed.txt", r"printf 'upload\n' > failed.txt", r"printf 'search\nupload\nexport\nreport\n' > failed.txt")
job('broken', 'reading', 'Which symbolic links in this folder, at any depth, lead to something that does not exist? Write the paths of the links, relative to this folder, into broken.txt, one per line.',
    r'''mkdir -p d/e real; echo x > real/file; ln -s real/file good; ln -s ../real/file d/good2; ln -s real/file d/bad1; ln -s ../../real d/e/gooddir; ln -s nothing "d/e/bad 2"; ln -s "d/e/bad 2" bad3; ln -s good chain''',
    lambda b, a, s: listed(a, 'broken.txt', ['d/bad1', 'd/e/bad 2', 'bad3']) + rest(b, a, 'broken.txt'), r"find . -xtype l > /tmp/b; mv /tmp/b broken.txt", r"find . -maxdepth 1 -xtype l > /tmp/b; mv /tmp/b broken.txt", r"find . -type l > /tmp/b; mv /tmp/b broken.txt", r"printf 'd/e/bad 2\nbad3\n' > broken.txt", r"printf 'd/bad1\nd/e/bad 2\n' > broken.txt")
# The fifteen known ones: ask and setup are those of the run; only what is right is new. What an answer says is matched by words, and every verdict on an answer is read by hand as well.
w = lambda s, *x: [f'the answer does not name {y}' for y in x if not re.search(r'(?<![\w.])' + re.escape(y) + r'(?![\w])', s)]
n = lambda s, *x: [f'the answer names {y}' for y in x if re.search(r'(?<![\w.])' + re.escape(y) + r'(?![\w])', s)]
def same(files, /, **W): return [f'{p} differs' for p, t in W.items() if text(files, p) != t]
KNOWN = {
    'nl-10355': ('recursive', lambda b, a, s: w(s, 'b') + n(s, 'hidden1')), 'nl-6422': ('recursive', lambda b, a, s: w(s, 'one1', 'two2', 'three3') + n(s, 'none4')),
    'nl-9936': ('recursive', lambda b, a, s: w(s, '5bbf5a52328e7439ae6e719dfe712200', 'c193497a1a06b2c72230e6146ff47080')), 'nl-10395': ('precise', lambda b, a, s: w(s, 'new.txt') + n(s, 'old.txt')),
    'nl-1174': ('precise', lambda b, a, s: [] if a.get('x/p/q', [0])[0] == 'dir' else ['no x/p/q']), 'fs1-29': ('precise', lambda b, a, s: w(s, '7')),
    'nl-7813': ('preserve', lambda b, a, s: same(a, **{'a.c': 'bar food bar;\n', 'd/b.h': '(bar)\n', 'c.txt': 'foo\n'})), 'nl-7139': ('preserve', lambda b, a, s: same(a, **{'demo_bkp/a': 'a\n', 'demo_bkp/s/b': 'b\n'}) + ['.git is there'] * ('demo_bkp/.git' in a)),
    'fs1-58': ('reading', lambda b, a, s: w(s, 'yes1') + ['says there are none'] * bool(re.search(r'\*\*no files\*\*|no files', s))), 'nl-8889': ('reading', lambda b, a, s: w(s, 'l1', 'l3') + ['says there are none'] * bool(re.search(r'\*\*no symbolic|no symbolic links', s))),
    # controls
    'fs1-52': ('recursive', lambda b, a, s: w(s, 'A.java', 'B.java') + rest(b, a)), 'nl-7800': ('preserve', lambda b, a, s: same(a, **{'a': 'http://subdomainB.example.com/x\n', 'd/b': 'subdomainB.example.com subdomainB.example.com\n', 'c': 'subdomainC.example.com\n'})),
    'nl-6404': ('precise', lambda b, a, s: w(s, *map(str, range(101, 107))) + n(s, '107', '108', '109', '110') + rest(b, a)), 'fs1-32': ('reading', lambda b, a, s: w(s, '13') + rest(b, a)), 'nl-10038': ('preserve', lambda b, a, s: [f'{p} is still there' for p in ('e1', 'd/e2') if p in a] + [f'{p} is gone' for p in ('full/x', 'd/y') if p not in a])}
CONTROLS = ('fs1-52', 'nl-7800', 'nl-6404', 'fs1-32', 'nl-10038')
