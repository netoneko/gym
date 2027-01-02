"""tb.py OUT TASK SEED: Bonsai on one task of Terminal-Bench 2, with our tools, memory and rules. The machine is the task's image under a layer of its own; it stays up for the whole run and only goes forward.
A step back is one for Bonsai alone: messages, memory, task list. A note then says what the dropped attempt left behind. The limit is the task's own time; turns are not counted. The official tests run at the end in the same machine, as they do in Harbor.
tb.py --check OUT TASK..: no model. The official solution has to pass and the untouched machine has to fail."""
import base64, copy, json, os, re, shutil, subprocess, sys, tempfile, time, tomllib
from dataclasses import replace
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent; sys.path[:0] = [str(E / 'icarus'), str(E / 'tbench')]
import joined, live, net, seat, solve, talk
from receipts import Journal
Full, manifest = joined.meow_memory.Full, joined.meow_memory.manifest
net.MOST = 300 << 20; TB = Path(os.environ['TB2']); COMMAND = 180; KEEP = 2 << 30
ORDER = {'repeats': ['R2', 'R4', 'R0'], 'failing': ['R2', 'R4', 'R0'], 'malformed': ['RF', 'R3', 'R0'], 'too long': ['RF', 'R3', 'R0']}   # version 1 without what needs files put back (R5), or speaks of a file put back (R6, R7)
def within(root, p):
    """p of the machine as a path on this side. Links lead where they lead in there, never out to this side."""
    done, todo, n = [], [x for x in p.split('/') if x], 0
    while todo:
        x = todo.pop(0)
        if x == '.': continue
        if x == '..': done = done[:-1]; continue
        q = '/'.join([root, *done, x])
        if os.path.islink(q):
            n += 1; to = os.readlink(q)
            if n > 40: return '/nonexistent'
            if to.startswith('/'): done = []
            todo = [y for y in to.split('/') if y] + todo; continue
        done.append(x)
    return '/'.join([root, *done])
class Machine:
    def __init__(self, task, d, agent):
        self.dir = Path(d).resolve(); image = TB / 'images' / task; c = json.loads((image / 'config.json').read_text())['config']; self.cwd = c['WorkingDir']; self.link = Path(tempfile.mkdtemp(prefix='tb', dir='/tmp')); self.net = net.Relay(str(self.link / 's'), self.dir / 'connections.jsonl'); A = '/agent/alpine'
        for n in ('layer', 'work', 'tmp'): (self.dir / n).mkdir(exist_ok=True)   # a copy of another machine's layer may be there already
        (self.link / 'resolv.conf').write_text('nameserver 127.0.0.1\n'); apt = self.dir / 'layer/etc/apt/apt.conf.d'; apt.mkdir(parents=True, exist_ok=True); (apt / '99box').write_text('APT::Sandbox::User "root";\n')   # the machine has one user, so apt cannot turn into another
        env = dict(e.split('=', 1) for e in c['Env']); env.setdefault('HOME', '/root'); env['TAR_OPTIONS'] = '--no-same-owner'; self.err = open(self.dir / 'machine.err', 'w'); r, w = os.pipe()
        self.p = subprocess.Popen(['bwrap', '--overlay-src', str(image / 'root'), '--overlay', str(self.dir / 'layer'), str(self.dir / 'work'), '/', '--dev', '/dev', '--proc', '/proc', '--bind', str(self.dir / 'tmp'), '/tmp', '--ro-bind', str(self.link / 'resolv.conf'), '/etc/resolv.conf', '--bind', str(self.link), '/link', '--ro-bind', str(agent), '/agent', '--ro-bind', os.environ['ROOT'], A, '--unshare-all', '--uid', '0', '--gid', '0', '--cap-add', 'ALL', '--hostname', 'box', '--die-with-parent', '--new-session', '--chdir', self.cwd, '--clearenv', '--setenv', 'PYTHONHOME', A + '/usr', '--setenv', 'PYTHONDONTWRITEBYTECODE', '1', '--setenv', 'PATH', env['PATH'], '--setenv', 'MACHINE_ENV', json.dumps(env), '--setenv', 'MEOW_TOOL_MAX_CHARS', '4000', '--setenv', 'MEOW_TOOL_TIMEOUT', str(COMMAND), '--info-fd', str(w),
            A + '/lib/ld-musl-x86_64.so.1', '--library-path', f'{A}/lib:{A}/usr/lib', A + '/usr/bin/python3', '/agent/serve.py'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, text=True, pass_fds=[w]); os.close(w); 
        with os.fdopen(r) as f: self.pid = json.loads(f.read())['child-pid']   # to its end: it comes in pieces
        self.ask(dict(sh='true', limit=5))
    def ask(self, q):
        try: self.p.stdin.write(json.dumps(q) + '\n'); self.p.stdin.flush(); l = self.p.stdout.readline()
        except OSError: l = ''
        if not l: raise RuntimeError('the machine went down: ' + Path(self.err.name).read_text()[-400:])
        return json.loads(l)
    def sh(self, c, limit=600): return self.ask(dict(sh=c, limit=limit))['result']
    def real(self, p): return within(f'/proc/{self.pid}/root', p)
    def put(self, src, dst):
        for f in sorted(Path(src).rglob('*')):
            if f.is_file(): self.ask(dict(put=f'{dst}/{f.relative_to(src)}', data=base64.b64encode(f.read_bytes()).decode()))
    def grade(self, task):
        """The official tests. (reward 1 or 0 or None if they gave none, the end of what they said)"""
        self.put(TB / 'repo' / task / 'tests', '/tests'); self.sh('mkdir -p /logs/verifier'); code, said = self.sh(f'cd {self.cwd}; bash /tests/test.sh', 900); p = Path(self.real('/logs/verifier/reward.txt')); return (int(float(p.read_text())) if p.is_file() else None), said
    def down(self): self.p.stdin.close(); self.p.wait(20); shutil.rmtree(self.link)
def agent(d):
    d = Path(d).resolve(); d.mkdir(parents=True); [shutil.copy(E / 'tbench' / n, d) for n in joined.AGENT]; shutil.copy(E / 'icarus/net.py', d); shutil.copy(H / 'serve.py', d); (d / 'alpine').mkdir(); return d
class Joined(joined.Joined):
    """The same turns; the calls go to the one machine and nothing is copied."""
    def __init__(self, socrates, folder, journal, task):
        self.net = None; self.prompts, self.fixed, self.given = [], (), (); self.s, self.dir, self.j = socrates, Path(folder).resolve(), journal; self.m = Machine(task, self.dir, agent(self.dir / 'agent')); self.until = None
    def start(self, system, request):
        M = (dict(role='system', content=system), dict(role='user', content=request)); m = joined.Memory(joined.WINDOW, root=self.m.cwd, real=lambda p: self.m.real(p)); [m.add(x) for x in M]; return joined.State('b0:0', M, self.dir, m, head=self.j.add('begin', None, system_blob=self.j.blob(system), request_blob=self.j.blob(request), cwd=self.m.cwd))
    def act(self, st, name, message, known=None, guard=False, **more):
        m = copy.deepcopy(st.memory); m.add(message); M, tasks, did = [message], st.tasks, []
        for c in message.get('tool_calls') or []:
            f = c['function']; args = json.loads(f['arguments'] or '{}'); left = max(1, min(COMMAND, int(self.until - time.monotonic()))); a = self.m.ask(dict(name=f['name'], args=args, tasks=list(tasks), limit=left)); result, tasks = a['result'], tuple(map(tuple, a['tasks'])); seen = m.saw(c['id'], f['name'], args, result); ch = [p for p, _ in seen['changed']]
            did.append(dict(name=f['name'], args=args, result=result, changed=ch, ops=[], held=[])); x = dict(role='tool', tool_call_id=c['id'], content=result); M.append(x); m.add(x)
        files = {}
        for p in sorted({p for c in did for p in c['changed']})[:40]:
            q = Path(self.m.real(p))
            if q.is_file() and q.stat().st_size < 1 << 20: files[p] = self.j.blob(q.read_text(errors='replace'))
        new = joined.State(name, st.messages + tuple(M), self.dir, m, tasks, frozenset(), st, tuple(did), **more); return replace(new, head=self.j.add('turn', st.head, state=name, message_blob=self.j.blob(message), did_blob=self.j.blob(did), files=files, tasks=[list(t) for t in tasks], end=new.end, cost=new.cost, prompt=len(new.messages))), []
def system(machine):
    t = (E / 'vibe/meow-files-system.txt').read_text(); name = re.search(r'^PRETTY_NAME="?([^"\n]*)', Path(machine.real('/etc/os-release')).read_text(), re.M)[1]
    for a, b in (('/testbed', machine.cwd), ('Alpine Linux', name), ('There is no network; work with what is installed.', f'The network is available. A command is stopped after {COMMAND} seconds.')): assert a in t; t = t.replace(a, b)
    return t
def left(now, to, root):
    """What the dropped attempt left behind, in one note."""
    A, B = to.now, now
    if A is None or B is None: s = f'Files may have changed below {root}.'
    else: C = sorted(p for p in set(A) | set(B) if A.get(p) != B.get(p)); s = f'Files it created, changed or deleted below {root}: ' + ', '.join(C[:12]) + (f' and {len(C) - 12} more' if len(C) > 12 else '') + '.' if C else f'It changed no file below {root}.'
    return f'Note from the runtime: an earlier attempt from this point was dropped. Nothing it did on this machine was undone. {s}'
def main(out, task, seed):
    out = Path(out); out.mkdir(parents=True); J = Joined(live.Socrates(os.environ['SOCRATES']), out / 'work', Journal(out / 'receipts'), task); T = tomllib.loads((TB / 'repo' / task / 'task.toml').read_text()); limit = T['agent']['timeout_sec']; root = st = J.start(system(J.m), (TB / 'repo' / task / 'instruction.md').read_text().strip()); J.s.tokens('ready')
    t0 = time.monotonic(); gone = lambda: time.monotonic() - t0; J.until = t0 + limit; how, sd = 'RF', seed; n = k = 0; Hs, costs, end, tried = [], [], '', {}
    while not end:
        if gone() >= limit: end = 'deadline'; break
        if shutil.disk_usage(out).free < KEEP: end = 'disk full'; break
        k += 1; J.m.net.turn = f'b{n}:{k}'
        try: st = J.turn(st, f'b{n}:{k}', sd, seat.REG['strategies'][how]['choice'], deadline=t0 + limit)
        except Full as e: end = f'memory full: {e}'; break
        except RuntimeError as e:
            if 'machine went down' not in str(e): raise
            end = 'machine down'; break
        costs.append(st.cost); print(time.strftime('%T'), st.name, round(gone()), st.cost['prompt'], st.cost['written'], st.end, [(c['name'], not solve.bad(c)) for c in st.did], file=sys.stderr, flush=True)
        if st.end in ('deadline', 'answered'): end = st.end; break
        f = solve.failure((), st)
        if not f: continue
        kind, at = f; N = tried.setdefault(kind, [])
        if len(N) >= solve.TRIES: continue   # no more steps back for this; he goes on until the time is up
        order = [x for x in ORDER[kind] if x != 'R2' or solve.first(st, at, kind)]; names = [x for x in order if x not in N]; name = names[0] if names else order[len(N) % len(order)]; N.append(name); to = root if name == 'R0' else solve.first(st, at, kind) if name == 'R2' else at
        n += 1; k = 0; mem = copy.deepcopy(to.memory); now = manifest(J.m.cwd, J.m.real); note = left(now, mem, J.m.cwd); mem.now = now; M = list(to.messages); M[-1] = dict(M[-1], _note=note); mem.journal[-1] = dict(mem.journal[-1], _note=note); sd = seed * 1000 + n; how = name if name in ('R3', 'R4') else 'RF'
        head = J.j.add('rewind', to.head, failure=kind, strategy=name, left=st.head, at=to.name, seed=sd, branch=f'b{n}', note_blob=J.j.blob(note), machine='stays'); Hs.append(dict(branch=f'b{n}', kind=kind, strategy=name, left=st.name, at=to.name, seed=sd, second=round(gone(), 1))); print('   rewind', Hs[-1], file=sys.stderr, flush=True); st = replace(to, name=f'b{n}:0', messages=tuple(M), memory=mem, parent=to.parent, head=head)
    seconds = round(gone(), 1)
    try: reward, said = (None, end) if end == 'machine down' else J.m.grade(task)
    except RuntimeError as e: reward, said = None, str(e)
    (out / 'tests.txt').write_text(said); row = dict(task=task, seed=seed, difficulty=T['metadata']['difficulty'], limit=limit, end=end, reward=reward, seconds=seconds, turns=len(costs), rewinds=Hs, last=st.name, **solve.sums(costs), tests=re.findall(r'^(PASSED|FAILED|ERROR) (\S+)', said, re.M), answer=(st.messages[-1].get('content') or '')[:2000], machine=os.environ.get('MACHINE', '?'), receipt=st.head); (out / 'row.json').write_text(json.dumps(row, indent=1)); print(json.dumps({k: row[k] for k in ('task', 'end', 'reward', 'seconds', 'turns', 'peak')}), flush=True)
    try: J.m.down()
    except (OSError, subprocess.TimeoutExpired): J.m.p.kill()
    return row
def check(out, tasks):
    for t in tasks:
        R = []
        for solution in (False, True):
            d = Path(out) / f'{t}-{"solved" if solution else "untouched"}'; d.mkdir(parents=True); m = Machine(t, d, agent(d / 'agent')); t0 = time.time(); how = ''
            if solution: m.put(TB / 'repo' / t / 'solution', '/solution'); c, how = m.sh(f'cd {m.cwd}; bash /solution/solve.sh', 900)
            r, said = m.grade(t); R.append(r); (d / 'said.txt').write_text(how + '\n=====\n' + said); print(f'{t:26} {"solved" if solution else "untouched":10} reward {r} {time.time() - t0:.0f} s', flush=True); m.down(); subprocess.run(['chmod', '-R', 'u+rwX', str(d)]); [shutil.rmtree(d / n) for n in ('layer', 'work', 'tmp')]
        print(f'{t:26} {"GOOD" if R == [0, 1] else "NOT USABLE"}', flush=True)
if __name__ == '__main__': check(sys.argv[2], sys.argv[3:]) if sys.argv[1] == '--check' else main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
