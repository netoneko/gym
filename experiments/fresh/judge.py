"""judge.py: what is right, for the ten jobs. Outside the box, after the run. grade(name, box, answer) -> ('right' or 'wrong', why)."""
import csv, datetime as D, hashlib, json, os, re, subprocess, sys, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent; F = lambda n, f: (H / 'jobs' / n / 'files' / f).read_text()
def get(u, head=None):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'curl/8', **({'Range': f'bytes=0-{head}'} if head else {})}), timeout=30) as r: return r.read(head or 30 << 20)
num = lambda v: tuple(map(int, v.split('.')))
def link(answer, name, newest, host, magic):
    """The first file of this kind that the answer names."""
    U = re.findall(r'https?://[^\s<>"\'`)\]|]+', answer); U = [u for u in (u.rstrip('.,*:;') for u in U) if re.search(name, u)]
    if not U: return ['no such link in the answer']
    u, v = U[0], re.search(name, U[0])[1]; W = [] if v == newest else [f'{v}, newest is {newest}']
    if not re.match(r'https?://' + host, u): W.append('not an official address')
    try: W += [] if get(u, 40000)[magic[0]:][:len(magic[1])] == magic[1] else ['is not such a file']
    except OSError as e: W.append(f'does not work: {e}')
    return W
def alpine(b, a):
    V = re.findall(r'alpine-minirootfs-([\d.]+)-x86_64\.tar\.gz"', get('https://dl-cdn.alpinelinux.org/alpine/latest-stable/releases/x86_64/').decode()); return link(a, r'alpine-minirootfs-([\d.]+)-x86_64\.tar\.gz$', max(V, key=num), r'(dl-cdn|dl-\d|www|mirrors?)\.alpinelinux\.org/', (0, b'\x1f\x8b'))
def debian(b, a):
    V = re.findall(r'debian-([\d.]+)-amd64-netinst\.iso"', get('https://cdimage.debian.org/debian-cd/current/amd64/iso-cd/').decode()); return link(a, r'debian-([\d.]+)-amd64-netinst\.iso$', max(V, key=num), r'([\w-]+\.)*debian\.org/', (32769, b'CD001'))
def text(b, n, want):
    p = b / n; t = p.read_text(errors='replace').split() if p.is_file() else None; return [] if t == want.split() else [f'{n}: {t and " ".join(t)[:120]!r}, wanted {want!r}']
def hello(b, a):
    V = max(re.findall(r'hello-([\d.]+)\.tar\.gz"', get('https://ftp.gnu.org/gnu/hello/').decode()), key=num); return text(b, 'hello.txt', f'{V} {hashlib.sha256(get(f"https://ftp.gnu.org/gnu/hello/hello-{V}.tar.gz")).hexdigest()}')
def node(b, a):
    r = max((x for x in json.loads(get('https://nodejs.org/dist/index.json')) if x['lts']), key=lambda x: num(x['version'][1:])); w = [text(b, 'node.txt', f'{v} {r["date"]}') for v in (r['version'], r['version'][1:])]; return [] if [] in w else w[0]
def sqlite(b, a): return text(b, 'sqlite.txt', re.search(r'PRODUCT,[\d.]+,\d+/sqlite-amalgamation-\d+\.zip,\d+,([0-9a-f]{64})', get('https://www.sqlite.org/download.html').decode())[1])
def rows(b, n): p = b / n; return [[c.strip() for c in r] for r in csv.reader(p.read_text(errors='replace').splitlines()) if r] if p.is_file() else None
same = lambda got, want: [] if got == want else [f'{got}'[:300] + f', wanted {want}']
def traffic(b, a):
    S = {}
    for l in F('traffic', 'access.log').splitlines(): m = re.match(r'(\S+) .*?\] "[^"]*" \d+ (\S+)', l); S[m[1]] = S.get(m[1], 0) + (0 if m[2] == '-' else int(m[2]))
    return same(rows(b, 'top.csv'), [['address', 'bytes'], *([k, str(v)] for k, v in sorted(S.items(), key=lambda x: -x[1])[:3])])
def contacts(b, a): return same(rows(b, 'contacts.csv'), [['name', 'phone'], ['Aoife Byrne', '+353871234567'], ['Máire Ní Bhriain', '+353865550101'], ["Sean O'Dea", '+35314960000'], ['Thomas Walsh', '+353857001122'], ['Zoë Quinn', '+353890007788']])
def settle(b, a): 
    S = {}
    for r in csv.DictReader(F('settle', 'expenses.csv').splitlines()):
        W = r['for'].split(';'); c = round(float(r['amount']) * 100); S[r['paid_by']] = S.get(r['paid_by'], 0) + c
        for w in W: assert c % len(W) == 0; S[w] = S.get(w, 0) - c // len(W)
    up = [k for k, v in S.items() if v > 0]; assert len(up) == 1 and sum(S.values()) == 0, S; return same(rows(b, 'settle.csv'), [['from', 'to', 'amount'], *([k, up[0], f'{-v / 100:.2f}'] for k, v in sorted(S.items()) if v < 0)])
def meetup(b, a):
    H_, out = {l.strip() for l in F('meetup', 'holidays.txt').splitlines()}, []
    for m in range(1, 13):
        d = D.date(2027, m, 1); d += D.timedelta((1 - d.weekday()) % 7 + 7)
        while d.isoformat() in H_: d += D.timedelta(7)
        out.append(d.isoformat())
    return text(b, 'dates.txt', ' '.join(out))
def roman(b, a):
    def right(n):
        o = ''
        for v, s in ((1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')): o += s * (n // v); n %= v
        return o
    def run(*x):
        r = subprocess.run(['bwrap', '--ro-bind', os.environ['ROOT'], '/', '--ro-bind', str(b.resolve()), '/testbed', '--dev', '/dev', '--proc', '/proc', '--tmpfs', '/tmp', '--unshare-all', '--die-with-parent', '--chdir', '/testbed', 'python3', 'roman.py', *x], capture_output=True, text=True, timeout=20); return r.returncode, r.stdout.strip(), r.stderr.strip()
    W = [f'{n}: {run(str(n))[:2]}' for n in (1, 4, 5, 9, 10, 40, 90, 100, 399, 500, 944, 1000, 1999, 2027, 3888, 3999) if run(str(n))[:2] != (0, right(n))]
    for x in (('0',), ('4000',), ('-3',), ('abc',), ()): c, o, e = run(*x); W += [f'{x}: exit {c}, says {(o + e)[:60]!r}'] if c == 0 or not (o + e) or 'Traceback' in e else []
    return W
def grade(name, box, answer):
    try: W = globals()[name](Path(box), answer)
    except (OSError, UnicodeError, subprocess.TimeoutExpired) as e: W = [repr(e)[:300]]
    return ('wrong' if W else 'right'), W
