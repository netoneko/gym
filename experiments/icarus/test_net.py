"""test_net.py: the web from a box: names, TLS, a redirect, what is refused, what is written down. Needs ROOT and the web."""
import json, tempfile, time
from pathlib import Path
import joined
from receipts import Journal
with tempfile.TemporaryDirectory() as t:
    t = Path(t); J = joined.Joined(None, t / 'w', Journal(t / 'j')); J.online(); s = J.begin('a:0', 's', 'r'); ask = lambda n, **a: J.tool(s.dir, n, a, ())[0]
    for n, a in (('bash', dict(command='curl -sIL http://www.netbsd.org/ | grep -i "^HTTP\\|^location"; uname -m')), ('python', dict(code='import urllib.request as u\nr=u.urlopen("https://www.rfc-editor.org/rfc/rfc1149.txt",timeout=20); print(r.status, len(r.read()))')), ('bash', dict(command='wget -qO- https://www.rfc-editor.org/rfc/rfc1149.txt | head -c 200 | wc -c')),
                 ('bash', dict(command='curl -s -m 5 -o /dev/null -w "%{http_code}\\n" http://192.168.1.1/; curl -s -m 5 http://127.0.0.1:8090/; curl -s -m 5 http://localhost.localdomain/; nc -w 3 192.168.1.1 22 </dev/null; curl -sm 8 http://127.0.0.1.nip.io/; curl -sm 5 http://nosuchname.invalid/; echo "end $?"; wget -qO- -T 5 http://nosuchname.invalid/; true'))): b = time.time(); print(n, '->', ask(n, **a)[-400:], f'({time.time() - b:.1f} s)')
    print((J.weblog / 'curl.jsonl').read_text()); print((J.weblog / 'connections.jsonl').read_text())
    C = [json.loads(l) for l in (J.weblog / 'connections.jsonl').read_text().splitlines()]; assert any(c['host'] == '127.0.0.1.nip.io' and c['failed'] for c in C) and not any(c['ip'] and c['ip'].startswith(('127.', '192.168.', '10.')) for c in C)
