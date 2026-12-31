"""play.py serve RAW RUNS OUT CASE | play.py say TEXT: a seat for Claude at GLM's table. Same tools and the same rules for `force`, but no limit on tries, words, messages or time (the user's wish).
All are counted: what came within GLM's 8 tries can be told apart.
Exploratory: Claude wrote the harness and knows what is tested. TEXT: turn N | go TURN WORD | diary ... | give up | anything for Socrates."""
import json, os, socket, sys, time
from pathlib import Path
SOCK = os.environ.get('PLAY_SOCK', '/tmp/play.sock')
if sys.argv[1] == 'say':
    s = socket.socket(socket.AF_UNIX); s.connect(SOCK); s.sendall(' '.join(sys.argv[2:]).encode()); s.shutdown(socket.SHUT_WR)
    print(b''.join(iter(lambda: s.recv(65536), b'')).decode()); sys.exit()
import hunt
from episode import write_json
hunt.WALL = hunt.TRIES = hunt.WORDS = 10 ** 9; raw, runs, out, name = Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5]; out.mkdir(parents=True, exist_ok=True)
c = next(c for c in json.loads(Path('cohort.json').read_text())['chosen'] if c['name'] == name); W = json.loads((runs / 'words.json').read_text())
k = hunt.Case(c, raw, W[name], hunt.Socrates(), 'glm-edit'); log = []; end = None
srv = socket.socket(socket.AF_UNIX); Path(SOCK).unlink(missing_ok=True); srv.bind(SOCK); srv.listen(); k.go_to(c['first'], 0); print('ready', flush=True)
while end is None:
    s, _ = srv.accept(); q = b''.join(iter(lambda: s.recv(65536), b'')).decode().strip(); t = time.monotonic(); right = False; w = q.split()
    try:
        if q == 'job': a = hunt.trace(k)
        elif w[0] == 'turn': a = '\n'.join(f'[{i * hunt.STEP}] {x!r}' for i, x in enumerate(k.words[int(w[1])]))
        elif w[0] == 'go': a = k.go_to(int(w[1]), int(w[2]))
        elif w[0] == 'diary': a = 'kept'
        elif q == 'give up': a = end = 'gave up'
        else: a, right = k.do(q)
    except (ValueError, IndexError) as e: a = f'not readable: {e}'
    log.append(dict(asked=q, answer=a, seconds=time.monotonic() - t))
    end = end or ('right' if right else k.spent())
    with open(out / f'{name}--claude.log.jsonl', 'a') as f: f.write(json.dumps(log[-1]) + '\n')   # the machine may go away
    s.sendall(f'{a}\n[{log[-1]["seconds"]:.0f} s; {k.started} tries, {k.used} words, {len(log)} messages{"; OVER: " + end if end else ""}]'.encode()); s.close()
k.close(); write_json(out / f'{name}--claude.json', dict(case=c, arm='claude', end=end, right=end == 'right', tries=k.tries, started=k.started, words=k.used, seconds=time.monotonic() - k.began, model='claude-opus-5-6', backend=os.environ.get('PLAY_BACKEND', 'cpu'), journal=k.journal, log=log))
