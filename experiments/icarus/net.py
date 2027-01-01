"""net.py: the web for a box that has no network. Two halves.
Inside (`python3 net.py SOCKET -- COMMAND..`): a name server on 127.0.0.1 gives every name an address of its own in 127.64.0.0/10; whoever connects there on port 80 or 443 is passed on by name through the unix socket. Then COMMAND runs.
Outside (`Relay`): connects to that name if all its addresses are public, and to nothing else: not to this machine, not to the home network. TLS goes through untouched. Every connection is written down. More than MOST bytes from one connection are cut off: nobody needs a whole image."""
import ipaddress, json, os, socket, struct, sys, threading, time
MOST, PORTS = 20 << 20, (80, 443)
def pipe(a, b, most=None, count=None):
    n = 0
    try:
        while (d := a.recv(65536)):
            b.sendall(d); n += len(d)
            if most and n > most: break
    except OSError: pass
    if count is not None: count.append(n)
    for s, how in ((a, socket.SHUT_RD), (b, socket.SHUT_WR)):
        try: s.shutdown(how)
        except OSError: pass
    if most and n > most:
        for s in (a, b):
            try: s.shutdown(socket.SHUT_RDWR)
            except OSError: pass
class Relay:
    def __init__(self, path, log): self.log, self.lock, self.turn = log, threading.Lock(), None; self.s = socket.socket(socket.AF_UNIX); self.s.bind(path); self.s.listen(64); threading.Thread(target=self.serve, daemon=True).start()
    def serve(self):
        while True: threading.Thread(target=self.one, args=(self.s.accept()[0],), daemon=True).start()
    def one(self, c):
        t = time.time(); why, up, down, ip = '', [], [], None; line = b''
        while not line.endswith(b'\n') and len(line) < 300:
            x = c.recv(1)
            if not x: return
            line += x
        name, port = line.decode(errors='replace').split(); port = int(port)
        if port == 53:   # does this name exist?
            try: socket.getaddrinfo(name, 443, socket.AF_INET, socket.SOCK_STREAM); c.sendall(b'1')
            except OSError: pass
            c.close(); return
        try:
            A = sorted({a[4][0] for a in socket.getaddrinfo(name, port, socket.AF_INET, socket.SOCK_STREAM)}) if port in PORTS else []; ok = bool(A) and all(ipaddress.ip_address(a).is_global for a in A)
            if not ok: why = 'not a public address' if A else 'port'
            else: ip = A[0]; r = socket.create_connection((ip, port), 15); r.settimeout(60); x = threading.Thread(target=pipe, args=(c, r, None, up), daemon=True); x.start(); pipe(r, c, MOST, down); x.join(5); r.close()
        except OSError as e: why = why or f'{type(e).__name__}: {e}'
        c.close()
        with self.lock, open(self.log, 'a') as f: f.write(json.dumps(dict(at=round(t, 2), turn=self.turn, host=name, port=port, ip=ip, sent=sum(up), received=sum(down), cut=sum(down) > MOST, seconds=round(time.time() - t, 2), failed=why)) + '\n')
def exists(path, name):
    with socket.socket(socket.AF_UNIX) as r: r.connect(path); r.sendall(f'{name} 53\n'.encode()); return r.recv(1) == b'1'
def answer(q, names, there=lambda n: True):
    """A DNS answer. Names get an address; whatever is no question for an IPv4 address gets an empty answer."""
    i, L = 12, []
    while q[i]: L.append(q[i + 1:i + 1 + q[i]].decode('ascii', 'replace')); i += q[i] + 1
    kind = struct.unpack('!H', q[i + 1:i + 3])[0]; name = '.'.join(L).lower(); ask = q[12:i + 5]
    known = '.' in name and (name in names or there(name))
    if kind != 1 or not known: return q[:2] + (b'\x81\x80' if known else b'\x81\x83') + b'\0\1\0\0\0\0\0\0' + ask
    n = names.setdefault(name, len(names) + 1); return q[:2] + b'\x81\x80\0\1\0\1\0\0\0\0' + ask + b'\xc0\x0c\0\1\0\1\0\0\0\x3c\0\4' + bytes([127, 64 + (n >> 16), n >> 8 & 255, n & 255])
def inside(path):
    names = {}; u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(('127.0.0.1', 53))
    def dns():
        while True:
            q, a = u.recvfrom(1500)
            try: u.sendto(answer(q, names, lambda n: exists(path, n)), a)
            except (IndexError, struct.error, OSError): pass
    def web(l, port):
        while True:
            c, _ = l.accept(); ip = c.getsockname()[0]; name = next((k for k, n in names.items() if bytes([127, 64 + (n >> 16), n >> 8 & 255, n & 255]) == socket.inet_aton(ip)), None)
            if not name: c.close(); continue
            r = socket.socket(socket.AF_UNIX); r.connect(path); r.sendall(f'{name} {port}\n'.encode()); [threading.Thread(target=pipe, args=p, daemon=True).start() for p in ((c, r), (r, c))]
    threading.Thread(target=dns, daemon=True).start()
    for p in PORTS: l = socket.create_server(('0.0.0.0', p), backlog=64); threading.Thread(target=web, args=(l, p), daemon=True).start()
if __name__ == '__main__':
    import subprocess; inside(sys.argv[1]); sys.exit(subprocess.run(sys.argv[3:]).returncode)
