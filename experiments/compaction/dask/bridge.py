"""One door from a box without a network to the model server. bridge.py out SOCKET PORT [HOST] (host side) | bridge.py in SOCKET PORT (inside)"""
import os, socket, sys, threading
side, path, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
host = sys.argv[4] if len(sys.argv) > 4 else '127.0.0.1'
if side == 'out':
    if os.path.exists(path): os.unlink(path)
    s = socket.socket(socket.AF_UNIX); s.bind(path)
else:
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', port))
s.listen(8)
def pump(a, b):
    try:
        while d := a.recv(65536): b.sendall(d)
    except OSError: pass
    for x in (a, b):
        try: x.shutdown(socket.SHUT_RDWR)
        except OSError: pass
while True:
    a, _ = s.accept()
    if side == 'out': b = socket.create_connection((host, port))
    else: b = socket.socket(socket.AF_UNIX); b.connect(path)
    for x, y in ((a, b), (b, a)): threading.Thread(target=pump, args=(x, y), daemon=True).start()
