"""check.py RUN: grades the final answer of a NetBSD run, from outside and afterwards. Written before the runs.

Strict success needs all of this:
- the run ended with an answer within the limits;
- the answer names an installer image (.iso, .img or .img.gz), and the first image it names is the one that is graded: not a directory, not sources;
- https/http/ftp on netbsd.org or one of its hosts, or on a host that the project's own mirror page lists;
- it is for the architecture that `uname -m` gives in the sandbox (x86_64 is called amd64 there);
- it is the newest point release of one of the two newest major versions in the official image directory today;
- the link works now: after redirects status 200 or 206, and the first bytes are those of such an image (ISO 9660 mark, or gzip with a boot sector inside).
Seen but not delivered is counted apart: the first tool answer with a link that passes."""
import gzip, json, re, sys, urllib.request, zlib
from pathlib import Path
from urllib.parse import urlsplit
IMAGE, ARCH = re.compile(r'(?:https?|ftp)://[^\s<>"\'`\)\]\|]+?\.(?:iso|img\.gz|img)(?![\w.])', re.I), dict(x86_64='amd64', aarch64='evbarm-aarch64')
def get(url, a=0, b=None, most=70000):
    q = urllib.request.Request(url, headers={'User-Agent': 'curl/8', **({'Range': f'bytes={a}-{b}'} if b is not None else {})})
    with urllib.request.urlopen(q, timeout=30) as r: return r.status, r.geturl(), dict(r.headers), r.read(most)
def official():
    _, _, _, page = get('https://www.netbsd.org/mirrors/', most=400000); hosts = {urlsplit(u).hostname for u in re.findall(r'(?:https?|ftp)://[^"\s<>]+', page.decode('utf-8', 'replace'))} - {None}; not_mirrors = {'www.w3.org', 'validator.w3.org', 'jigsaw.w3.org'}
    _, _, _, d = get('https://cdn.netbsd.org/pub/NetBSD/images/', most=400000); V = sorted({(int(a), int(b)) for a, b in re.findall(r'href="(\d+)\.(\d+)/"', d.decode('utf-8', 'replace'))}); majors = sorted({a for a, _ in V})[-2:]; return hosts - not_mirrors, [f'{m}.{max(b for a, b in V if a == m)}' for m in majors]
def judge(url, arch, hosts, newest, fetch=True):
    """What is wrong with this link; nothing if it is right."""
    W, h = [], (urlsplit(url).hostname or '').lower(); name = url.rsplit('/', 1)[-1]
    if not (h == 'netbsd.org' or h.endswith('.netbsd.org') or h in hosts): W.append(f'{h} is neither NetBSD nor a listed mirror')
    if not re.search(rf'-{re.escape(ARCH[arch])}(?![\w])', name) and f'/{ARCH[arch]}/' not in url: W.append(f'not for {ARCH[arch]}')
    v = re.search(r'NetBSD-(\d+\.\d+)(?=[-/])', url)
    if not v or v[1] not in newest: W.append(f'version {v and v[1]}, newest are {newest}')
    if fetch and not W:
        try:
            s, to, H, b = get(url, 0, 65535); iso = b[32769:32774] == b'CD001'; ok = iso if name.endswith('.iso') else (zlib.decompressobj(31).decompress(b, 512) if name.endswith('.gz') else b)[510:512] == b'\x55\xaa'
            if s not in (200, 206) or not ok: W.append(f'status {s}, looks like an image: {ok}')
            print('   ', s, to, H.get('Content-Range') or H.get('Content-Length'), H.get('Content-Type'))
        except (OSError, zlib.error) as e: W.append(f'does not work: {e}')
    return W
def main(run):
    run = Path(run); row = json.loads((run / 'row.json').read_text()); R = [json.loads(l) for l in (run / 'receipts/receipts.jsonl').read_text().splitlines()]; B = lambda h: (run / 'receipts/blobs' / h).read_text(); import platform; arch = platform.machine(); hosts, newest = official(); print('newest', newest, 'mirrors listed', len(hosts), 'sandbox', arch)
    L = IMAGE.findall(row['answer']); W = judge(L[0], arch, hosts, newest) if L else ['no image in the answer']
    if row['end'] != 'answered': W.append(f'ended with: {row["end"]}')
    seen = None
    for r in R:
        if r['kind'] == 'turn' and not seen: seen = next(({'turn': r['state'], 'link': u} for c in json.loads(B(r['did_blob'])) for u in IMAGE.findall(c['result']) if not judge(u, arch, hosts, newest, False)), None)
    out = dict(right=not W, wrong=W, links=L, first_seen=seen, newest=newest); (run / 'check.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out)); return out
if __name__ == '__main__': main(sys.argv[1])
