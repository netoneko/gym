"""proxy.py SOCKET LOG SERVER SETTINGS [TRIM.json]: the only way out of the box: a Unix socket, behind it the model server. Sets the same sampler, seed and thinking limit in every request, whatever the harness asked for, and keeps every request and answer. With TRIM tools are taken out or get a shorter description, their parameters keep theirs; the prompt loses what was said of the tools that are gone; and the turns are made to alternate as Mistral's template demands, which Vibe's compaction does not: user turns in a row become one, and an assistant turn is put between a tool result and a user turn. Only the two paths a harness needs are passed on."""
import http.client, json, os, socketserver, sys, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler
SOCK, LOG, SERVER, SET = sys.argv[1], sys.argv[2], urllib.parse.urlparse(sys.argv[3]), json.loads(sys.argv[4]); TRIM = json.load(open(sys.argv[5])) if sys.argv[5:] else None; lock, n, t0 = threading.Lock(), [0], time.monotonic()
def cut(s):
    """Each rule: from its first words up to its second (a heading stays, other words go), or to the end, something else is put."""
    for a, b, new in TRIM['prompt']:
        i = s.find(a)
        if i < 0: continue
        j = len(s) if b is None else s.find(b, i)
        if j >= 0: s = s[:i] + new + s[j + (0 if b is None or b.startswith('#') else len(b)):]
    return s
def fit(q):
    if 'tools' in q: q['tools'] = [t for t in q['tools'] if TRIM['tools'].get(t['function']['name'], '') is not None]
    for t in q.get('tools') or []:
        f = t['function']; f['description'] = TRIM['tools'].get(f['name'], f['description'])
        for p in f['parameters'].get('properties', {}).values():
            if 'description' in p: p['description'] = cut(p['description'])
    for m in q['messages']:
        if m['role'] == 'system' and isinstance(m['content'], str): m['content'] = cut(m['content'])
    M = []
    for m in q['messages']:
        before = M[-1]['role'] if M else None
        if m['role'] == 'user' and before == 'user' and isinstance(m['content'], str) and isinstance(M[-1]['content'], str): M[-1] = dict(M[-1], content=M[-1]['content'] + '\n\n' + m['content']); continue
        if m['role'] == 'user' and before == 'tool': M.append(dict(role='assistant', content='I have read the result.'))
        if m['role'] == 'assistant' and before == 'assistant': M.append(dict(role='user', content='Go on.'))
        M.append(m)
    q['messages'] = M
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def address_string(self): return 'box'
    def log_message(self, *a): pass
    def send(self, code, body, kind='application/json'): self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path.split('?')[0] not in ('/v1/models', '/props', '/health'): return self.note(None, None, 404) or self.send(404, b'{}')
        c = http.client.HTTPConnection(SERVER.hostname, SERVER.port, timeout=30); c.request('GET', self.path); r = c.getresponse(); self.send(r.status, r.read())
    def note(self, asked, answer, status, **k):
        with lock: n[0] += 1; open(LOG, 'a').write(json.dumps(dict(n=n[0], at=round(time.monotonic() - t0, 2), path=self.path, status=status, asked=asked, answer=answer, **k), ensure_ascii=False) + '\n')
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        if self.path in ('/apply-template', '/tokenize'):     # meow counts its prompt: nothing is written by the model
            c = http.client.HTTPConnection(SERVER.hostname, SERVER.port, timeout=60); c.request('POST', self.path, raw, {'Content-Type': 'application/json'}); r = c.getresponse(); return self.send(r.status, r.read())
        if self.path.split('?')[0] != '/v1/chat/completions': self.note(raw.decode(errors='replace')[:2000], None, 404); return self.send(404, b'{}')
        q = json.loads(raw); own = {k: q.get(k) for k in SET}; q.update({k: v for k, v in SET.items() if v is not None})
        if TRIM is not None: fit(q)
        if q.get('stream'): q['stream_options'] = dict(q.get('stream_options') or {}, include_usage=True)
        a = time.monotonic(); c = http.client.HTTPConnection(SERVER.hostname, SERVER.port, timeout=600); got = []; first = None
        try:
            c.request('POST', self.path, json.dumps(q), {'Content-Type': 'application/json'}); r = c.getresponse(); kind = r.getheader('Content-Type') or 'application/json'
            if not q.get('stream') or r.status != 200: b = r.read(); got.append(b); self.send(r.status, b, kind)
            else:
                self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Connection', 'close'); self.end_headers(); self.close_connection = True
                while b := r.read1(65536): first = first or time.monotonic() - a; got.append(b); self.wfile.write(b); self.wfile.flush()
            self.note(q, b''.join(got).decode(errors='replace'), r.status, seconds=round(time.monotonic() - a, 2), first=first and round(first, 2), own=own)
        except OSError as e: self.note(q, b''.join(got).decode(errors='replace'), 0, seconds=round(time.monotonic() - a, 2), own=own, broke=type(e).__name__)
        finally: c.close()
class S(socketserver.ThreadingMixIn, socketserver.UnixStreamServer): daemon_threads = True
if os.path.exists(SOCK): os.unlink(SOCK)
S(SOCK, H).serve_forever()
