"""receipts.py: what happened, in a file that is only added to. Each receipt names the hash of its parent, so branches and generations form a tree; long things are kept once, by their hash. A hash shows that a receipt was not changed, not that it is true."""
import hashlib, json
from pathlib import Path
SCHEMA = 1
def canon(x): return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
def digest(x): return hashlib.sha256((x if isinstance(x, bytes) else canon(x).encode())).hexdigest()
class Journal:
    def __init__(self, folder):
        self.dir = Path(folder); (self.dir / 'blobs').mkdir(parents=True, exist_ok=True); self.file = self.dir / 'receipts.jsonl'; self.known = {r['hash']: r for r in map(json.loads, self.file.read_text().splitlines())} if self.file.exists() else {}
    def blob(self, x):
        d = x.encode() if isinstance(x, str) else canon(x).encode(); h = digest(d); p = self.dir / 'blobs' / h
        if not p.exists(): p.write_bytes(d)
        return h
    def add(self, what, parent, **body):
        assert parent is None or parent in self.known, 'a receipt without its parent'
        r = dict(schema=SCHEMA, kind=what, parent=parent, **body); r['hash'] = digest(r)
        if r['hash'] not in self.known:
            with self.file.open('a') as f: f.write(canon(r) + '\n')
            self.known[r['hash']] = r
        return r['hash']
def check(folder):
    """Every receipt has its own hash, its parent before it, its blobs, and the files of the sandbox it names. The faults found."""
    d = Path(folder); seen, bad = set(), []
    for n, line in enumerate((d / 'receipts.jsonl').read_text().splitlines()):
        r = json.loads(line); h = r.pop('hash')
        if digest(r) != h: bad.append(f'{n}: changed')
        if r['parent'] is not None and r['parent'] not in seen: bad.append(f'{n}: no parent')
        for k, v in r.items():
            if k.endswith('_blob') and v is not None and (not (d / 'blobs' / v).exists() or digest((d / 'blobs' / v).read_bytes()) != v): bad.append(f'{n}: {k}')
        for n2, v in (r.get('files') or {}).items():
            if not (d / 'blobs' / v).exists() or digest((d / 'blobs' / v).read_bytes()) != v: bad.append(f'{n}: file {n2}')
        seen.add(h)
    return bad
