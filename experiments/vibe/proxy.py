"""proxy.py SOCKET LOG SERVER SETTINGS: the only way out of the box: a Unix socket, behind it the model server. Sets the same sampler, seed and thinking limit in every request, whatever the harness asked for, and keeps every request and answer. Only the two paths a harness needs are passed on."""
import http.client, json, os, socketserver, sys, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler
SOCK, LOG, SERVER, SET = sys.argv[1], sys.argv[2], urllib.parse.urlparse(sys.argv[3]), json.loads(sys.argv[4]); lock, n, t0 = threading.Lock(), [0], time.monotonic()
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
        if self.path.split('?')[0] != '/v1/chat/completions': self.note(raw.decode(errors='replace')[:2000], None, 404); return self.send(404, b'{}')
        q = json.loads(raw); own = {k: q.get(k) for k in SET}; q.update({k: v for k, v in SET.items() if v is not None})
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
