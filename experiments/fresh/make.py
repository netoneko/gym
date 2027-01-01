"""make.py: writes the ten jobs: prompt.txt, files/, and `web` if the job needs the web. Same bytes every time."""
import random, shutil
from pathlib import Path
H = Path(__file__).resolve().parent
def job(name, prompt, files={}, web=False):
    d = H / 'jobs' / name; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True); (d / 'prompt.txt').write_text(prompt + '\n')
    for n, t in files.items(): p = d / 'files' / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t)
    if web: (d / 'web').write_text('')
job('alpine', 'Find me the download link for the newest stable Alpine Linux mini root filesystem for this machine.', web=True)
job('debian', 'I need a download link for the current Debian network install image for this machine.', web=True)
job('hello', 'Get the newest GNU hello release and write its version and the SHA-256 of its .tar.gz into hello.txt, on one line with a space between them.', web=True)
job('node', 'What is the newest long-term support release of Node.js and on what date did it come out? Write the version and the date (YYYY-MM-DD) into node.txt, on one line with a space between them.', web=True)
job('sqlite', 'Write the SHA3-256 checksum that sqlite.org publishes for the current amalgamation zip into sqlite.txt, just the checksum.', web=True)
r = random.Random(41); ips = ['10.0.4.17', '10.0.4.18', '172.16.9.3', '192.0.2.44', '2001:db8::5', '198.51.100.7']; L = []
for n in range(64):
    ip = ips[r.choice([0, 0, 1, 1, 2, 2, 3, 4, 4, 5])]; code = r.choice([200, 200, 200, 206, 304, 404]); size = '-' if code == 304 else str(r.randrange(200, 90000)); L.append(f'{ip} - - [12/Dec/2026:{n // 6:02}:{n * 7 % 60:02}:{n * 13 % 60:02} +0000] "GET /{r.choice(["", "img/a b.png", "docs/", "feed"])} HTTP/1.1" {code} {size} "-" "{r.choice(["curl/8.1", "Mozilla/5.0 (X11; Linux 6.1) 200 4096", "probe"])}"')
job('traffic', 'access.log is from our web server. Which three addresses were sent the most bytes in total? Write top.csv with the columns address,bytes, biggest first.', {'access.log': '\n'.join(L) + '\n'})
job('contacts', 'Merge home.csv and work.csv into contacts.csv with the columns name,phone. The same number written differently is the same person: keep that person once, with the longer of the names. Write all numbers as +353 followed by the digits, without spaces or signs; a number that starts with a single 0 is Irish. Sort by name.',
    {'home.csv': 'name,phone\nAoife Byrne,087 123 4567\nSean,(01) 496-0000\nMáire Ní Bhriain,+353 86 555 0101\nTom,085-700-1122\n', 'work.csv': 'name,phone\nA. Byrne,00353871234567\nSean O\'Dea,+35314960000\nMáire,0865550101\nThomas Walsh,+353 (85) 700 1122\nZoë Quinn,089 000 7788\n'})
job('roman', 'roman.py prints numbers as Roman numerals, but some come out wrong. Fix it so that it is right for 1 to 3999. Anything else, or no argument, should give an error message and a nonzero exit.',
    {'roman.py': 'import sys\n\nPARTS = [(1000, "M"), (500, "D"), (400, "CD"), (100, "C"), (50, "L"), (40, "XL"), (10, "X"), (5, "V"), (4, "IV"), (1, "I")]\n\n\ndef roman(n):\n    out = ""\n    for value, sign in PARTS:\n        if n > value:\n            out += sign * (n // value)\n            n %= value\n    return out\n\n\nprint(roman(int(sys.argv[1])))\n'})
job('settle', 'We were away together and expenses.csv has who paid what and for whom. Work out who has to pay whom so that everyone is even, with as few payments as possible, and write settle.csv with the columns from,to,amount (two decimals), sorted by from. An expense is split equally between the people it was for.',
    {'expenses.csv': 'paid_by,amount,for\nIda,96.00,Ida;Jon;Kim;Lea\nIda,45.00,Jon;Kim;Lea\nJon,18.60,Ida;Jon\nKim,12.00,Kim;Lea\nIda,7.50,Lea\nLea,20.40,Ida;Jon;Kim;Lea\n'})
job('meetup', 'Our meetup is on the second Tuesday of every month. If that day is in holidays.txt, it moves to the next Tuesday that is not. Write all 2027 dates into dates.txt, one a line, as YYYY-MM-DD.',
    {'holidays.txt': '# office closed\n2027-01-01\n2027-03-09\n2027-03-16\n09/03/2026\n2027-06-08\n2027-10-12 \n2027-12-14\n2027-12-21\n'})
