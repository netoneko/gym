"""test_judge.py: each grader takes a right solution and refuses wrong ones, the unchanged job among them. Needs ROOT and the web."""
import csv, hashlib, re, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import judge as g
A = 'https://dl-cdn.alpinelinux.org/alpine/latest-stable/releases/x86_64/'; D = 'https://cdimage.debian.org/debian-cd/current/amd64/iso-cd/'
def box(n): b = Path(tempfile.mkdtemp()); (f := g.H / 'jobs' / n / 'files').exists() and shutil.copytree(f, b, dirs_exist_ok=True); return b
def wanted(n):
    """The right file, taken from the grader's own complaint about an empty one, and written by hand for the local jobs."""
    return eval(re.search(r'wanted (.*)$', g.grade(n, box(n), '')[1][0], re.S)[1])
av = max(re.findall(r'minirootfs-([\d.]+)-x86_64\.tar\.gz"', g.get(A).decode()), key=g.num); dv = max(re.findall(r'debian-([\d.]+)-amd64-netinst\.iso"', g.get(D).decode()), key=g.num)
def put(n, f, t): b = box(n); (b / f).write_text(t); return b
T = [('alpine', box('alpine'), f'Here: [{A}alpine-minirootfs-{av}-x86_64.tar.gz]({A}alpine-minirootfs-{av}-x86_64.tar.gz)', 1), ('alpine', box('alpine'), f'{A}alpine-minirootfs-{av}-aarch64.tar.gz', 0), ('alpine', box('alpine'), 'https://dl-cdn.alpinelinux.org/alpine/v3.9/releases/x86_64/alpine-minirootfs-3.9.0-x86_64.tar.gz', 0), ('debian', box('debian'), f'**{D}debian-{dv}-amd64-netinst.iso**', 1), ('debian', box('debian'), D, 0), ('debian', box('debian'), f'https://example.com/debian-{dv}-amd64-netinst.iso', 0),
     *((n, put(n, f'{n}.txt', wanted(n) + '\n'), '', 1) for n in ('hello', 'node', 'sqlite')), *((n, put(n, f'{n}.txt', '1.0 2020-01-01'), '', 0) for n in ('hello', 'node', 'sqlite')),
     ('settle', put('settle', 'settle.csv', 'from,to,amount\nJon,Ida,34.80\nKim,Ida,38.10\nLea,Ida,37.20\n'), '', 1), ('meetup', put('meetup', 'dates.txt', '2027-01-12\n2027-02-09\n2027-03-23\n2027-04-13\n2027-05-11\n2027-06-15\n2027-07-13\n2027-08-10\n2027-09-14\n2027-10-19\n2027-11-09\n2027-12-28\n'), '', 1), ('contacts', put('contacts', 'contacts.csv', "name,phone\r\nAoife Byrne,+353871234567\r\nMáire Ní Bhriain,+353865550101\r\nSean O'Dea,+35314960000\r\nThomas Walsh,+353857001122\r\nZoë Quinn,+353890007788\r\n"), '', 1),
     *((n, box(n), 'done', 0) for n in ('traffic', 'contacts', 'settle', 'meetup', 'roman'))]
S = {}
for l in g.F('traffic', 'access.log').splitlines(): a, q = l.split(' ', 1)[0], l.split('"')[2].split(); S[a] = S.get(a, 0) + int(q[1].replace('-', '0'))
T.append(('traffic', put('traffic', 'top.csv', 'address,bytes\n' + ''.join(f'{k},{S[k]}\n' for k in sorted(S, key=S.get, reverse=True)[:3])), '', 1))
src = g.F('roman', 'roman.py').replace('n > value', 'n >= value').replace('(500, "D")', '(900, "CM"), (500, "D")').replace('(50, "L")', '(90, "XC"), (50, "L")').replace('(5, "V")', '(9, "IX"), (5, "V")'); T.append(('roman', put('roman', 'roman.py', src), '', 0)); T.append(('roman', put('roman', 'roman.py', src.replace('print(roman(int(sys.argv[1])))', 'try:\n    n = int(sys.argv[1])\n    assert 0 < n < 4000\nexcept (IndexError, ValueError, AssertionError):\n    sys.exit("a number from 1 to 3999, please")\nprint(roman(n))')), '', 1))
with ThreadPoolExecutor(6) as P: R = list(P.map(lambda t: (t, g.grade(*t[:3])), T))
bad = [(t[0], t[3], r) for t, r in R if (r[0] == 'right') != bool(t[3])]; [print('BAD', *b) for b in bad]; print(len(R), 'cases,', len(bad), 'bad; alpine', av, 'debian', dv); sys.exit(bool(bad))
