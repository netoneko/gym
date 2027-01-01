"""joined.py: Meow's prompt, tools and memory with Bonsai in Socrates, so that every turn can be gone back to. A State is everything there is after a turn: the messages, the files (/testbed, /tmp, home), the task list, what was read, the memory's ledger. It is never changed; going on makes a new one.
Environment: ROOT, the Alpine root; SOCRATES, the command that starts him; SOCRATES_PUT where he runs on another machine."""
import copy, importlib.util, json, os, shutil, subprocess, sys, tempfile, time
from dataclasses import dataclass, replace
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / 'recovery')]
import live, talk
from world import CALLS, opened, steady, unread
_s = importlib.util.spec_from_file_location('meow_memory', H.parent / 'tbench/memory.py'); meow_memory = importlib.util.module_from_spec(_s); _s.loader.exec_module(meow_memory); Memory = meow_memory.Memory   # there is another memory.py beside the sandbox
TOOLS = json.loads((H / 'tools.json').read_text()); LIMITS = dict(turn=4096, thought=256, together=True); WINDOW, CHUNK, BATCH = 24576, 192, 512; AGENT = ('meow.py', 'automaton.py', 'pyimports.py', 'filetools.py', 'memory.py')
@dataclass(frozen=True)
class State:
    name: str
    messages: tuple            # the prompt's
    dir: Path                  # box, tmp, home
    memory: Memory
    tasks: tuple = ()
    read: frozenset = frozenset()
    parent: 'State' = None
    did: tuple = ()            # calls of the turn that led here: name, args, result, changed, ops, held
    written: str = ''
    end: str = ''              # answered, malformed, too long, context
    cost: dict = None
    head: str = None
    def line(self): return (self.parent.line() if self.parent else []) + [self]
class Joined:
    def __init__(self, socrates, folder, journal): self.fixed = (); self.net = None; self.prompts = []; self.s, self.dir, self.j = socrates, Path(folder).resolve(), journal; self.agent = self.dir / 'agent'; self.agent.mkdir(parents=True); [shutil.copy(H.parent / 'tbench' / n, self.agent) for n in AGENT]; shutil.copy(H / 'tool.py', self.agent)
    def place(self, name, old=None):
        d = self.dir / 'states' / name.replace(':', '-'); d.mkdir(parents=True)
        if old: [subprocess.run(['cp', '-a', str(old / n), str(d / n)], check=True) for n in ('box', 'tmp', 'home')]
        else: [(d / n).mkdir() for n in ('box', 'tmp', 'home')]
        return d
    def online(self):
        """The web for the tools, through net.py. What curl and Python asked for and got is written down beside what they print."""
        import net
        shutil.copy(H / 'net.py', self.agent); self.link = Path(tempfile.mkdtemp(prefix='ic', dir='/tmp')); self.weblog = self.dir / 'web'; self.weblog.mkdir(); self.net = net.Relay(str(self.link / 's'), self.weblog / 'connections.jsonl'); (self.link / 'resolv.conf').write_text('nameserver 127.0.0.1\n'); (self.link / 'curlrc').write_text('write-out = "%output{>>/log/curl.jsonl}{\\"tool\\":\\"curl\\",\\"method\\":\\"%{method}\\",\\"url\\":\\"%{url}\\",\\"status\\":\\"%{response_code}\\",\\"final\\":\\"%{url_effective}\\",\\"redirects\\":%{num_redirects},\\"to\\":\\"%{redirect_url}\\",\\"type\\":\\"%{content_type}\\",\\"bytes\\":%{size_download}}\\n"\n')
        (self.link / 'sitecustomize.py').write_text('''import http.client as h, json
def get(self, *a, _get=h.HTTPConnection.getresponse, **k):
    r = _get(self, *a, **k)
    try:
        with open("/log/curl.jsonl", "a") as f: f.write(json.dumps(dict(tool="python", url=f"{'https' if self.port == 443 else 'http'}://{self.host}{getattr(self, '_path', '')}", method=self._method, status=r.status, to=r.getheader("Location"), type=r.getheader("Content-Type"), length=r.getheader("Content-Length"))) + "\\n")
    except Exception: pass
    return r
def put(self, m, u, *a, _put=h.HTTPConnection.putrequest, **k): self._path = u; return _put(self, m, u, *a, **k)
h.HTTPConnection.getresponse, h.HTTPConnection.putrequest = get, put
''')
    def web(self):
        """The box's arguments for it, and what goes before the command."""
        if not self.net: return [], []
        ro = lambda a, b: ['--ro-bind', str(a), b]; return ['--cap-add', 'CAP_NET_BIND_SERVICE', *ro(self.link / 'resolv.conf', '/etc/resolv.conf'), '--bind', str(self.link), '/link', '--bind', str(self.weblog), '/log'], ['python3', '/agent/net.py', '/link/s', '--']
    def begin(self, name, system, request, files=None):
        d = self.place(name)
        if files: subprocess.run(['cp', '-a', f'{files}/.', str(d / 'box')], check=True)
        if self.net: u = d / 'home/.local/lib/python3.14/site-packages'; u.mkdir(parents=True); shutil.copy(self.link / 'sitecustomize.py', u / 'usercustomize.py'); shutil.copy(self.link / 'curlrc', d / 'home/.curlrc')   # only so that requests are written down
        M = (dict(role='system', content=system), dict(role='user', content=request)); m = Memory(WINDOW, root='/testbed', real=real(d)); [m.add(x) for x in M]
        self.given = tuple(sorted(p.name for p in (d / 'box').iterdir())); return State(name, M, d, m, head=self.j.add('begin', None, system_blob=self.j.blob(system), request_blob=self.j.blob(request), given=list(self.given)))
    def tool(self, d, name, args, tasks):
        """One call in the files of d. (result, tasks, what it opened)"""
        with tempfile.NamedTemporaryFile(dir=self.dir, prefix='st-') as log:
            a = ['strace', '-f', '-y', '-qq', '-s', '4096', '-e', f'trace={CALLS}', '-o', log.name, 'bwrap', '--ro-bind', os.environ['ROOT'], '/', '--dev', '/dev', '--proc', '/proc', '--bind', str(d / 'tmp'), '/tmp', '--bind', str(d / 'box'), '/testbed', *(x for n in self.fixed for x in ('--ro-bind', str(d / 'box' / n), f'/testbed/{n}')), '--bind', str(d / 'home'), '/root', '--ro-bind', str(self.agent), '/agent', *self.web()[0], '--unshare-all', '--uid', '0', '--gid', '0', '--die-with-parent', '--new-session', '--chdir', '/testbed', '--clearenv',
                 *(x for k, v in dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin', HOME='/root', LANG='C.UTF-8', PYTHONDONTWRITEBYTECODE='1', MEOW_TOOL_TIMEOUT='60', MEOW_TOOL_MAX_CHARS='4000', MEOW_PY_IMPORTS='0', MEOW_TOOL_SYNTAX='').items() for x in ('--setenv', k, v)), *self.web()[1], 'python3', '/agent/tool.py']
            p = subprocess.run(a, input=json.dumps(dict(name=name, args=args, tasks=list(tasks))), capture_output=True, text=True, timeout=90)
            if p.returncode: raise RuntimeError(f'the box is broken: {p.stderr[-500:]}')
            r = json.loads(p.stdout); return r['result'], tuple(map(tuple, r['tasks'])), opened(Path(log.name).read_text(errors='replace'))
    def act(self, st, name, message, known=None, guard=False, **more):
        """The state after an assistant message: its calls are run in a copy, one after the other, and all answers go back together. known: answers that were recorded; they are kept, and `differs` says where this box gave another."""
        d = self.place(name, st.dir); m = copy.deepcopy(st.memory); m.real = real(d); m.add(message); M, tasks, read, did, differs = [message], st.tasks, st.read, [], []
        for i, c in enumerate(message.get('tool_calls') or []):
            f = c['function']; args = json.loads(f['arguments'] or '{}'); held = []
            if guard:
                t = self.place(f'{name}.try{i}', d); _, _, ops = self.tool(t, f['name'], args, tasks); held = unread(ops, self.given, read, self.given); shutil.rmtree(t)
            if held: result, ops = f"Not run: this would write over {', '.join(held)}, which no command has read yet. Read it first.\nExit status: 1", []
            else: result, tasks, ops = self.tool(d, f['name'], args, tasks)
            read = read | {x for k, x in ops if k == 'read'}
            if known:
                if plain(known[i]) != plain(result): differs.append([known[i], result])
                result = known[i]
            seen = m.saw(c['id'], f['name'], args, result); did.append(dict(name=f['name'], args=args, result=result, changed=[p for p, _ in seen['changed']], ops=ops, held=held)); x = dict(role='tool', tool_call_id=c['id'], content=result); M.append(x); m.add(x)
        files = {str(p.relative_to(d / 'box')): self.j.blob(p.read_text(errors='replace')) for p in sorted((d / 'box').rglob('*')) if p.is_file() and not p.is_symlink() and p.stat().st_size < 1 << 20}
        new = State(name, st.messages + tuple(M), d, m, tasks, read, st, tuple(did), **more); return replace(new, head=self.j.add('turn', st.head, state=name, message_blob=self.j.blob(message), did_blob=self.j.blob(did), files=files, read=sorted(read), tasks=[list(t) for t in tasks], end=new.end, cost=new.cost, prompt=len(new.messages))), differs
    def turn(self, st, name, seed, choice=(0.7, 0.8), guard=False, thought='', deadline=None):
        """Bonsai's next turn from a state. thought: the beginning of its thought, kept from before."""
        t0 = time.monotonic(); M, packed = list(st.messages), None; count = lambda X: len(self.s.tokens(talk.render(X, TOOLS))); ids = self.s.tokens(talk.render(M, TOOLS))
        if len(ids) >= st.memory.trigger:
            m = copy.deepcopy(st.memory); M, packed = m.compact(count, st.tasks); st = replace(st, messages=tuple(M), memory=m, head=self.j.add('compaction', st.head, **{k: v for k, v in packed.items() if k != 'files'})); ids = self.s.tokens(talk.render(M, TOOLS))
        common = lambda a, b: next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))); shared = max((common(ids, p) for p in self.prompts), default=0); why = 'first' if not self.prompts else 'compaction' if packed else 'goes on' if shared == len(self.prompts[-1]) else 'goes back or differs'; self.prompts.append(ids)
        own = self.s.tokens(thought) if thought else []; f = f'icarus-{os.getpid()}'; (self.dir / f'{f}.json').write_text(json.dumps(dict(schema=1, case=name, intent='icarus', names='bash', split='icarus', seed=seed, first=None, grade={}, tools=TOOLS, limits=LIMITS, turns=[dict(prompt_ids=ids, output_ids=own, before=dict(tasks=[], page=[]), events=[])])))
        if self.s.put:
            with open(self.dir / f'{f}.json') as h: subprocess.run(live.shlex.split(self.s.put.replace('{}', f'{f}.json')), stdin=h, check=True, timeout=60, stderr=subprocess.DEVNULL)
        n = 0
        for x in ('unbreak all', f'load {f} 0', f'seek {len(own)}', 'reset', f'choice {choice[0]} {choice[1]}', f'seed {seed}'): self.s.ask(x); n += self.s.new
        t1 = time.monotonic()
        while True:
            v = self.s.ask(f'run {CHUNK}')
            if v['stopped'] != 'limit': break
            if deadline and time.monotonic() > deadline: v['stopped'] = 'deadline'; break
        t2 = time.monotonic(); calls = [(c['op'], c['args']) for c in v['calls']] if v['stopped'] == 'action' and v['action'] != 'malformed' else []
        end = '' if calls else {'answer': 'answered', 'action': 'malformed'}.get(v['stopped'], v['stopped']); written = thought + v['written']; cost = dict(prompt=len(ids), read=n, written=len(v['words']), before=round(t1 - t0, 2), write=round(t2 - t1, 2), packed=packed and dict(before=packed['journal_tokens'], after=packed['tokens'], seconds=packed['seconds']), seed=seed, choice=list(choice), reading=dict(why=why, shared=shared, needed=len(ids) - 1 - min(shared, len(ids) - 1) // BATCH * BATCH, again=max(0, n - (len(ids) + len(own) - min(shared, len(ids) - 1) // BATCH * BATCH)), kept=self.s.spent.get('kept'), bytes=self.s.spent.get('bytes'), most=self.s.spent.get('most'), evicted=self.s.spent.get('evicted')))
        new, _ = self.act(st, name, talk.reply(written, calls, name), guard=guard, written=written, end=end, cost=cost); new.cost['tools'] = round(time.monotonic() - t2, 2); return new
def real(d): return lambda p: str(d / 'box') + p[8:] if p == '/testbed' or p.startswith('/testbed/') else str(d / 'tmp') + p[4:] if p.startswith('/tmp/') else str(d / 'home') + p[5:] if p.startswith('/root/') else os.environ['ROOT'] + p
def plain(text): return sorted(steady(text).splitlines())   # output and errors of one program may come in either order
def recorded(J, folder, files, upto, name='m'):
    """States from a run of the real Meow: its messages as they were, its files made again by running its calls. (states, differences)"""
    R = [json.loads(l) for l in open(Path(folder) / 'requests.jsonl')]; M = R[upto]['asked']['messages']; S = [J.begin(f'{name}:0', M[0]['content'], M[1]['content'], files)]; D = []; i = 2
    while i < len(M):
        j = i + 1
        while j < len(M) and M[j]['role'] == 'tool': j += 1
        new, differs = J.act(S[-1], f'{name}:{len(S)}', M[i], [m['content'] for m in M[i + 1:j]]); S.append(new); D += differs; i = j
    return S, D
