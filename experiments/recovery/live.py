"""live.py: a job done by Bonsai under Socrates, that can go back. A state is the tokens so far, the sandbox before every turn, and what was read and what passed; it is never changed, going on makes a new one.
Going back writes a small run file with the tokens up to the place; Socrates opens it and reads only what he has not kept."""
import json, os, re, shlex, subprocess, sys, time
from dataclasses import dataclass, field, replace
from pathlib import Path
from world import World, absent, call, unread
TAIL = [248046, 198, 248045, 74455, 198, 248068, 198]; CLOSE, CALL = 248069, 248058
REPEATS = 3; MOST = 768   # the most tokens of one turn in Socrates
class Refused(Exception): pass
class Spent(Exception): pass
class Socrates:
    put = os.environ.get('SOCRATES_PUT')   # where he runs on another machine: a command that takes a run file as input, {} its name
    def __init__(self, command): self.p = subprocess.Popen(shlex.split(command), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1); self.read = 0; self.new = 0
    def ask(self, line):
        assert '\n' not in line; self.p.stdin.write(line + '\n'); self.p.stdin.flush(); out = self.p.stdout.readline()
        while out and not out.startswith('{'): out = self.p.stdout.readline()   # the HIP library prints there too
        if not out: raise RuntimeError('Socrates is gone')
        d = json.loads(out); self.spent = d.get('spent') or {}; n = (d.get('spent') or {}).get('words', self.read); self.new, self.read = n - self.read, n
        if 'refused' in d: raise Refused(d['refused'])
        return d['result']
    def tokens(self, text): return self.ask('tokens ' + json.dumps(text))['tokens']
class Ledger:
    """One account for a job: every token and every second, in branches that are kept and in those that are not. Cost: tokens written, plus tokens read divided by READ, as reading is about that much faster."""
    READ = 12
    def __init__(self, cost=None, seconds=None): self.cost, self.seconds, self.t = cost, seconds, {}
    def add(self, what, tokens=0, seconds=0.): a = self.t.setdefault(what, [0, 0.]); a[0] += tokens; a[1] += seconds
    def used(self): return sum(a[0] if k == 'write' else a[0] / self.READ for k, a in self.t.items()), sum(a[1] for a in self.t.values())
    def words(self): return MOST if self.cost is None else max(1, min(MOST, int(self.cost - self.used()[0])))
    def left(self): n, s = self.used(); return (self.cost is None or n < self.cost) and (self.seconds is None or s < self.seconds)
@dataclass(frozen=True)
class Turn:
    start: int            # where its own tokens begin
    end: int
    before: World         # the sandbox before its command
    after: World          # and after it
    commands: tuple
    passed: tuple         # which parts hold after it
    wrote: tuple          # parts whose file it wrote
    written: str
    read: frozenset = frozenset()   # files anything has read up to its end
    held: tuple = ()      # inputs for whose sake a command of it was not run
    would: tuple = ()     # inputs the guard held or, where it is off, would have held
    absent: tuple = ()    # programs it asked for that are not there
    receipt: str = None
@dataclass(frozen=True)
class State:
    tokens: tuple
    turns: tuple
    world: World
    end: str = ''         # '', 'answered', 'too long', 'context', 'turns', or a failure
    failure: dict = None
    head: str = None      # hash of the last receipt
    read: frozenset = frozenset()   # what had been read before the first turn: not empty after a compaction
    root: str = None      # receipt of the begin, or of the compaction
class Job:
    """What the runtime may know: the request, the parts as sentences with their output files, the given files, and for each part whether it passes now. The tests themselves are never shown to the model."""
    def __init__(self, job):
        self.job = job; self.parts = job['parts']; self.out = [p['out'] for p in self.parts]; self.base = World()
        for p in self.parts: assert not self.base.run(p['setup'])[1], p
        self.given = self.base.content(); edits = self.edits = {p['out'] for p in self.parts if p.get('edit')} & set(self.given); self.fixed = {n: d for n, d in self.given.items() if n not in edits}   # what no part asks to change
    def passed(self, w): return tuple(w.holds(p['test']) for p in self.parts)
    def final(self, w): have = w.content(); return all(self.passed(w)) and all(have.get(n) == d for n, d in self.fixed.items())
def marks(w, names):
    D = {}
    for n in names:
        p = w.dir / n
        if p.is_file() or p.is_symlink(): s = p.lstat(); D[n] = (s.st_ino, s.st_mtime_ns, s.st_size)
    return D
class Runner:
    def __init__(self, socrates, folder, journal, limits, live=None): self.s, self.dir, self.j, self.limits, self.n = socrates, Path(folder), journal, limits, 0; self.live = live or (lambda *a: None)
    def begin(self, job, tokens, **about): h = self.j.add('begin', None, about=about, tokens=len(tokens), given_blob=self.j.blob({k: v.decode(errors='replace') if isinstance(v, bytes) else v for k, v in job.given.items()})); return State(tuple(tokens), (), job.base, head=h, root=h)
    def back(self, st, turn, word, note=None):
        """The state as it was at a word of a turn; with a note put behind the last answer."""
        t = st.turns[turn]; head = st.tokens[:t.start]
        if note: assert list(head[-7:]) == TAIL and word == 0; head = head[:-7] + tuple(self.s.tokens('\n\n' + note)) + tuple(TAIL)
        return replace(st, tokens=head + st.tokens[t.start:t.start + word], turns=st.turns[:turn], world=t.before, end='', failure=None), len(head)
    def go(self, job, st, start, seed, choice, ledger, guard=False, stop=True, until=None, name='x'):
        """From a state on, turn by turn. start: where the turn that is being written began. stop: end at a failure that is certain. until: a part; end as soon as it passes."""
        self.n += 1; f = f'live-{os.getpid()}'; (self.dir / f'{f}.json').write_text(json.dumps(dict(schema=1, case=name, intent='bash job', names='bash', split='search', seed=seed, first=None, grade={}, turns=[dict(prompt_ids=list(st.tokens[:start]), output_ids=list(st.tokens[start:]), before=dict(tasks=[], page=[]), events=[])])))
        t0 = time.monotonic()
        if getattr(self.s, 'put', None):
            with open(self.dir / f'{f}.json') as h: subprocess.run(shlex.split(self.s.put.replace('{}', f'{f}.json')), stdin=h, check=True, timeout=60, stderr=subprocess.DEVNULL)
        self.s.ask('unbreak all'); self.s.ask(f'load {f} 0'); n = self.s.new; self.s.ask(f'seek {len(st.tokens) - start}'); n += self.s.new
        for x in ('reset', f'choice {choice[0]} {choice[1]}', f'seed {seed}'): self.s.ask(x)
        ledger.add('read again', n, time.monotonic() - t0); base, first = st.tokens, start; T, w, read, tokens = list(st.turns), st.world, (st.turns[-1].read if st.turns else st.read), list(base); passed = st.turns[-1].passed if st.turns else job.passed(w); seen = 0; done = 0; end, failure, head = '', None, st.head
        while not end:
            if not ledger.left(): end = 'budget'; break
            if len(T) >= self.limits['turns']: end = 'turns'; break
            t0 = time.monotonic(); n = ledger.words(); v = self.s.ask(f'run {n}'); wrote_now = len(v['words']) - seen; ledger.add('write', wrote_now, time.monotonic() - t0); seen = len(v['words']); tokens = list(base) + v['words']; new = v['calls'][done:]; before = w; C, wrote, held, would = [], [], [], []
            if v['stopped'] == 'action' and v['action'] != 'malformed' and new and all(c['op'] == 'bash' for c in new):
                for c in new:
                    t0 = time.monotonic(); trial = World(copy=w); was = marks(trial, job.out); out, status, ops = call(trial, c['args']); bad = forbidden(job, w, trial, ops, read); would += bad
                    if bad and guard:
                        trial.close(); held += bad; out, status = ' '.join(f'Not run: this would change {n}, which was given to you and must stay as it is.' if n in job.fixed else f'Not run: this would write over {n}, which no command has read yet. Read it first.' for n in bad), 1; ops = []
                    else: read = read | {f for k, f in ops if k == 'read'}; now = marks(trial, job.out); w = trial; wrote += [i for i, n in enumerate(job.out) if now.get(n) != was.get(n)]
                    C.append(dict(args=c['args'], output=out, status=status, ops=ops)); ledger.add('commands', 0, time.monotonic() - t0)
                done += len(new); t0 = time.monotonic(); passed = job.passed(w); ledger.add('checks', 0, time.monotonic() - t0)
            elif n < MOST and v['stopped'] not in ('action', 'answer') and wrote_now >= n: end = 'budget'   # cut in the middle of a turn: whatever it was going to be does not count
            else: end = {'answer': 'answered', 'action': 'unreadable call'}.get(v['stopped'], v['stopped'])
            T.append(Turn(first, len(tokens), before, w, tuple(C), passed, tuple(dict.fromkeys(wrote)), v['written'], read, tuple(held), tuple(dict.fromkeys(would)), tuple(sorted({a for c in C for a in absent(c['output'])}))))
            head = self.j.add('turn', head, n=len(T) - 1, seed=seed, choice=list(choice), tokens=len(tokens), written_blob=self.j.blob(v['written']), commands_blob=self.j.blob(C), passed=list(map(int, passed)), wrote=list(T[-1].wrote), held=list(held), would=sorted(set(would)), absent=list(T[-1].absent), end=end, files={n: self.j.blob(d if isinstance(d, str) else d.decode(errors='replace')) for n, d in w.content().items()}); T[-1] = replace(T[-1], receipt=head); self.live(T[-1])
            failure = diagnose(job, T, end, self.limits['writes'], st.read)
            if until is not None and passed[until] and not (failure and failure['kind'] in ('unread input', 'input changed')): end, failure = 'passed', None; break
            if failure and (stop or end): end = end or 'failed'; break
            if all(passed) and end == 'answered': break
            if end: break
            failure = None; t0 = time.monotonic()
            try: v = self.s.ask('answer ' + json.dumps([f"{c['output']}\nExit status: {c['status']}" for c in C]))
            except Refused as e:
                if 'context' not in str(e): raise
                end = 'context'; failure = diagnose(job, T, end, self.limits['writes'], st.read); break
            ledger.add('read answers', len(v['words']) - seen, time.monotonic() - t0); seen = len(v['words']); tokens = list(base) + v['words']; first = len(tokens)
        return State(tuple(tokens), tuple(T), w, end, failure, head, st.read, st.root)
def forbidden(job, before, after, ops, read):
    """Given files a command may not do this to: change one that no part asks to change, read or not; empty or replace one to be edited that nothing has read."""
    bad = unread(ops, job.edits, read, job.edits)
    if any(k != 'read' and f in job.fixed for k, f in ops): a, b = before.content(), after.content(); bad += [n for n in job.fixed if a.get(n) != b.get(n)]
    return bad
def since(T, i):
    """The turns after the one at which part i last held."""
    last = max((n for n, t in enumerate(T) if t.passed[i]), default=-1); return range(last + 1, len(T))
def diagnose(job, T, end, most, read=frozenset()):
    f = failed(job, T, end, most, read)
    return f and dict(f, absent=sorted({a for t in T[f['turn']:] for a in t.absent}))
def failed(job, T, end, most, read):
    """A failure that is certain by what the runtime sees, or None. Certain: an input is not what it was; a file to be edited was emptied or replaced unread and does not pass; Bonsai went on to another file, or has finished, while a part it wrote does not pass; it wrote the same part wrong `most` times; it ran the same command for the third time with the same answer and nothing more passed since."""
    t = T[-1]; ops = [(k, f) for c in t.commands for k, f in c['ops']]
    if any(k != 'read' and f in job.fixed for k, f in ops):
        have, had = t.after.content(), t.before.content()
        for n, d in job.fixed.items():
            if have.get(n) != d and had.get(n) == d:
                part = next((i for i, p in enumerate(t.passed) if not p), 0)
                return dict(kind='unread input' if unread(ops, [n], T[-2].read if len(T) > 1 else read) else 'input changed', part=part, turn=len(T) - 1, file=n)
    for i, p in enumerate(job.parts):
        if p.get('edit') and not t.passed[i] and job.out[i] in unread(ops, job.edits, T[-2].read if len(T) > 1 else read, job.edits): return dict(kind='unread input', part=i, turn=len(T) - 1, file=job.out[i])
    same = lambda x: tuple((json.dumps(c['args']), c['output']) for c in x.commands)
    if t.commands and not t.wrote:
        R = [n for n in range(len(T)) if same(T[n]) == same(t) and T[n].passed == t.passed]
        if len(R) >= REPEATS: return dict(kind='repeats', part=next((i for i, p in enumerate(t.passed) if not p), 0), turn=R[1], file=None)
    for i in range(len(job.parts)):
        if t.passed[i]: continue
        W = [n for n in since(T, i) if i in T[n].wrote]
        if W and (end or len(W) >= most or any(set(T[n].wrote) - {i} for n in range(W[0], len(T)))): return dict(kind='wrong output', part=i, turn=W[0], file=job.out[i])
    if end:
        for i in range(len(job.parts)):
            if not t.passed[i]: return dict(kind='never written', part=i, turn=len(T) - 1, file=job.out[i])
    return None
