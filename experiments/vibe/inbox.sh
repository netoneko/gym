#!/bin/sh
# inbox.sh HARNESS: inside the box: port 8080 is the socket; then the harness, on /request.txt, in /testbed
python3 -c '
import socket,threading
def pipe(a,b):
    try:
        while d:=a.recv(65536): b.sendall(d)
    except OSError: pass
    for s in(a,b):
        try: s.shutdown(socket.SHUT_RDWR)
        except OSError: pass
l=socket.create_server(("127.0.0.1",8080)); open("/tmp/up","w").close()
while 1:
    c,_=l.accept(); u=socket.socket(socket.AF_UNIX); u.connect("/link/s"); [threading.Thread(target=pipe,args=p,daemon=True).start() for p in((c,u),(u,c))]
' &
while [ ! -e /tmp/up ]; do sleep 0.05; done; rm /tmp/up
case $1 in
  vibe) exec /opt/vibe/bin/vibe --prompt-file /request.txt --auto-approve --max-turns "$TURNS" --time-limit "$SECONDS_MAX" --output streaming --output-dir /log/vibe ;;
  meow) exec python3 -u /agent/meow.py < /request.txt ;;
esac
