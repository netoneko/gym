"""watch.py OUT SEED TASK..: W2, the watchdog after 33 turns, with Bonsai on Terminal-Bench 2 in the contract (done, and version 1's steps back). One run goes up to the end of turn 33. If it has not ended, its machine is stopped and copied, and from that one place there are three ways on, each in its own copy and with the time that was left:
  on       nothing happens; he goes on with the seed he had
  back     he goes back to `checkpoint`, with another seed and version 1's note of what the dropped attempt left
  again    a new conversation: the request, what has changed on the machine, and what was tried
A fourth copy is graded as it stands at turn 33. Programs that were still running are gone in every copy; how many is written down. Turns that were thrown away count as turns. W2 happens once."""
import copy, json, os, re, shutil, subprocess, sys, time, tomllib, traceback
from dataclasses import replace
from pathlib import Path
import contract as c, long as L
from contract import tb, joined
AT, RESERVE, ARMS = int(os.environ.get('W2', '33')), 30, ('on', 'back', 'again')
bad = tb.solve.bad
class Pause(Exception): pass
class Watched(L.Long):
    """Stops where turn AT + 1 would begin; by then version 1 has had its say about turn AT."""
    count, limit, way = 0, None, ''
    def turn(self, st, name, seed, choice=None, **k):
        if self.limit and self.count >= self.limit: raise Pause(st, seed)
        name = self.way + name; assert name not in {x.name for x in st.line()}, f'two turns called {name}'   # a call's id comes from its turn's name, and the memory looks calls up by id
        self.count += 1; return super().turn(st, name, seed, **k)
def error(x):
    l = [y.strip() for y in x['result'].splitlines() if y.strip()][:-1]; return re.sub(r'\d+', '#', l[-1])[:160] if l else ''
def checkpoint(st):
    """(state, why), by what is in the line alone: before the first turn of the error that came most often, if it came in three turns or more; else before the first call that was made three times or more; else, or if that lies in the last five turns, before the first turn that changed a file. Never before the end of turn 2."""
    line = st.line(); T = line[1:]; early = line[min(2, len(line) - 1)]; place = lambda x: x.parent if len(x.parent.line()) > 2 else early; G, C = {}, {}
    for x in T:
        for e in {error(y) for y in x.did if bad(y)} - {''}: G.setdefault(e, []).append(x)
        for k in {json.dumps([y['name'], y['args']]) for y in x.did}: C.setdefault(k, []).append(x)
    for D, why in ((G, 'error'), (C, 'call')):
        most = max(D.values(), key=len, default=[])
        if len(most) >= 3 and most[0] not in T[-5:]: return place(most[0]), f'{why} in {len(most)} turns'
    x = next((x for x in T if any(y['changed'] for y in x.did)), None); return (place(x), 'first change') if x and x not in T[-5:] else (early, 'turn 2')
def noted(J, to, note):
    mem = copy.deepcopy(to.memory); mem.now = tb.manifest(J.m.cwd, J.m.real); M = list(to.messages); M[-1] = dict(M[-1], _note=note); mem.journal[-1] = dict(mem.journal[-1], _note=note); return replace(to, messages=tuple(M), memory=mem, parent=to.parent, head=J.j.add('note', to.head, note_blob=J.j.blob(note)))
def tried(turns):
    R = []
    for x in turns:
        for y in x.did:
            a = ' '.join(str(y['args'].get('command') or y['args'].get('code') or y['args'].get('source') or y['args'].get('path') or y['args']).split()); R.append(f"- {y['name']}: {a[:140]}{'...' if len(a) > 140 else ''} -> " + ('failed: ' + error(y)[:100] if bad(y) and y['name'] in ('bash', 'python') else 'done'))
    return (f'(the first {len(R) - 30} are left out)\n' if len(R) > 30 else '') + '\n'.join(R[-30:])
def snapshot(J, d):
    """The machine is stopped; its layer and /tmp are what the copies are made from."""
    n = int(J.m.sh('ls -d /proc/[0-9]* | wc -l', 5)[1].split()[0]); J.m.down(); return dict(layer=J.m.dir, processes=n)
def copied(J, snap, task, d):
    d.mkdir(parents=True); subprocess.run(['unshare', '-r', 'cp', '-a', str(snap['layer'] / 'layer'), str(snap['layer'] / 'tmp'), str(d)], check=True); J.m = tb.Machine(task, d, J.dir / 'agent')
def drop(d):   # only our own copies
    subprocess.run(['chmod', '-R', 'u+rwX', str(d)], stderr=subprocess.DEVNULL); [shutil.rmtree(d / n, ignore_errors=True) for n in ('layer', 'work', 'tmp')]
def row(r, turns, **more):
    C = r['costs']; return dict(end=r['end'], seconds=r['seconds'], turns=len(C), written=sum(x['written'] for x in C), read=sum(x['read'] for x in C), dropped=r['dropped'], answer=r['answer'][:2000], saved=[s[:800] for s in r['saved']], **more)
def graded(J, task, out, name):
    try: reward, said = J.m.grade(task)
    except RuntimeError as e: reward, said = None, str(e)
    (out / f'tests-{name}.txt').write_text(said); return dict(reward=reward, tests=re.findall(r'^(PASSED|FAILED|ERROR) (\S+)', said, re.M))
def close(J):
    try: J.m.down()
    except Exception: J.m.p.kill()
def run(out, task, seed, model, order):
    out.mkdir(parents=True); T = tomllib.loads((tb.TB / 'repo' / task / 'task.toml').read_text()); limit = T['agent']['timeout_sec']; J = Watched(model, out / 'work', tb.Journal(out / 'receipts'), task); J.limit = AT; joined.TOOLS = L.TOOLS + [c.DONE]; text, request = c.system(tb.system(J.m)), (tb.TB / 'repo' / task / 'instruction.md').read_text().strip(); root = J.start(text, request); model.tokens('ready'); turns, Hs, T1 = [], [], {}; R = dict(task=task, seed=seed, limit=limit, at=AT, machine=os.environ.get('MACHINE', '?'))
    def say(s, at): turns.append(s); print(time.strftime('%T'), task, s.name, at, s.cost['prompt'], s.cost['written'], s.end, [(x['name'], not bad(x)) for x in s.did], file=sys.stderr, flush=True)
    t0 = time.monotonic()
    try: r = c.go(J, root, seed, limit, True, None, say, L.steps(J, root, seed, Hs, T1))
    except Pause as p: (st, sd), gone = p.args, time.monotonic() - t0
    else: R['first'] = row(r, turns, rewinds=Hs) | graded(J, task, out, 'first'); close(J); drop(J.dir); return R
    left = limit - gone; first = list(turns); R['first'] = dict(end='33', seconds=round(gone, 1), turns=len(first), written=sum(x.cost['written'] for x in first), rewinds=list(Hs)); snap = snapshot(J, out); R['first']['processes'] = snap['processes']; J.limit = None; choice = J.choice
    if left < RESERVE: R['first']['end'] = '33, no time left'; order = ()
    d = out / 'at33'; copied(J, snap, task, d); R['at33'] = graded(J, task, out, 'at33'); close(J); drop(d)
    to, why = checkpoint(st); R['checkpoint'] = dict(turn=len(to.line()) - 1, of=len(st.line()) - 1, why=why)
    for arm in order:
        d = out / arm; copied(J, snap, task, d); J.choice, J.way = choice, arm + '-'; h, tr = list(Hs), copy.deepcopy(T1); turns.clear(); s, sd2, base = st, sd, root; J.j.add('way', st.head, arm=arm, left=round(left))
        if arm == 'back': s, sd2 = noted(J, to, tb.left(tb.manifest(J.m.cwd, J.m.real), to.memory, J.m.cwd)), seed * 1000 + 900
        if arm == 'again':
            note = f'Note from the runtime: this work has been going on for {AT} turns without an end, so the conversation starts again here. Nothing done on this machine was undone. ' + tb.left(tb.manifest(J.m.cwd, J.m.real), root.memory, J.m.cwd).split('undone. ', 1)[1] + '\nWhat was tried, oldest first:\n' + tried(first); s = base = J.start(text, request + '\n\n' + note); sd2 = seed * 1000 + 900
        r = c.go(J, s, sd2, left, True, None, say, L.steps(J, base, seed * 10 + 1 + ARMS.index(arm), h, tr)); R[arm] = row(r, turns, rewinds=h[len(Hs):]) | graded(J, task, out, arm); close(J); drop(d); print(time.strftime('%T'), task, arm, r['end'], R[arm]['reward'], r['seconds'], len(r['costs']), flush=True); (out / 'row.json').write_text(json.dumps(R, indent=1))
    drop(J.dir); return R
if __name__ == '__main__':
    out, seed, model = Path(sys.argv[1]), int(sys.argv[2]), None; out.mkdir(parents=True, exist_ok=True); STOP = os.environ.get('LAST', '9999')   # HHMM after which no task is begun
    for i, t in enumerate(sys.argv[3:]):
        if (out / t).exists(): continue
        if time.strftime('%H%M') >= STOP: print('not begun:', t, flush=True); continue
        try: model = model or tb.live.Socrates(os.environ['SOCRATES_BONSAI']); r = run(out / t, t, seed, model, ARMS[i % 3:] + ARMS[:i % 3]); (out / t / 'row.json').write_text(json.dumps(r, indent=1))
        except Exception as e: traceback.print_exc(); model and model.p.kill(); model = None; r = dict(task=t, end='broken', why=repr(e)[:300])
        print(time.strftime('%T'), t, {k: (v.get('end'), v.get('reward')) for k, v in r.items() if isinstance(v, dict) and k != 'checkpoint'}, flush=True)
        with open(out / 'rows.jsonl', 'a') as f: f.write(json.dumps(r) + '\n')
