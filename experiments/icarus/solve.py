"""solve.py OUT TASK SEED: one errand with everything joined: Meow's prompt, tools and memory, Bonsai in Socrates, and recovery by fixed rules. No supervisor. The rules see receipts only, never a grader.
A failure is one of these, each certain from the receipts:
  repeats       the same call gave the same answer for the third time, and the files are as they were at the second
  failing       three turns in a row in which every call failed with the same last line of error
  unread input  a given file that nothing had read was written over
  malformed / too long   the turn was no usable answer
Everything counts toward 600 s and 60 turns: reading, writing, tools, copies, branches that are given up. At most 8 branches for one kind of failure. An edit that did not match is left to Bonsai: its receipt says what to do. An answer ends the job, right or not.
Environment: as joined.py."""
import json, os, random, re, sys, time
from dataclasses import replace
from pathlib import Path
import joined, live, seat
from receipts import Journal
VERSION, SECONDS, TURNS, TRIES = 1, 600, 60, 8
ORDER = {'stale': ['RF', 'R0', 'R4'], 'repeats': ['R2', 'R7', 'R4', 'R6', 'R0'], 'failing': ['R2', 'R7', 'R6', 'R4', 'R0'], 'unread input': ['R5', 'R2', 'R0'], 'malformed': ['RF', 'R3', 'R7', 'R0'], 'too long': ['RF', 'R3', 'R7', 'R0']}   # the brief's table, over the strategies of recovery/registry.json
bad = lambda c: not c['result'].endswith('Exit status: 0')
def failure(given, st):
    """(kind, the state before the first turn of what failed) or None. Turns from before a rewind count as well: they are in the line."""
    L = st.line(); t = L[-1]
    if t.end and t.end != 'answered': return ('too long' if t.end in ('too long', 'context') else t.end, t.parent)
    if not t.did: return None
    if (joined.unread([o for c in t.did for o in c['ops']], given, t.parent.read, given)): return 'unread input', t.parent
    key = lambda x: json.dumps([[c['name'], c['args'], c['result']] for c in x.did]); files = lambda x: x.memory.calls and next(reversed(x.memory.calls.values()))['state']
    same = [x for x in L[1:] if x.did and key(x) == key(t) and files(x) == files(t)]
    if len(same) >= 3: return 'repeats', same[1].parent
    if len(L) > 3 and all(x.did and all(map(bad, x.did)) for x in L[-3:]) and len({c['result'].splitlines()[-2:-1][0] if len(c['result'].splitlines()) > 1 else '' for x in L[-3:] for c in x.did}) == 1: return 'failing', L[-3].parent
    return None
def first(st, at, kind):
    """The same for a job on the web, where files say nothing about the approach: the state before the first turn of what repeats or fails. None if that is the start of the job: going there is R0."""
    if kind == 'repeats':
        key = lambda x: json.dumps([[c['name'], c['args'], c['result']] for c in x.did]); at = next(x for x in st.line() if x.did and key(x) == key(st)).parent
    return at if at.parent else None
def clean(st, at):
    """Before the approach: the state before the turn that last changed a file, as seen from `at`; else the start."""
    return next((x.parent for x in reversed(at.line()) if x.parent and any(c['changed'] for c in x.did)), at.line()[0])
ASK = 'Note from the runtime: the last turns brought no new information and changed nothing. If the request is fulfilled, give your final answer now. If not, name what is still missing and do something different.'
LAST, DULL = 6, 5
META = re.compile(r'^(Exit status: .*|\[.*(lines? \d+|end of file).*\])$')
def dull(L):
    """For each state of a line: did its turn bring nothing? No line that the line had not shown before, no file changed, no task changed."""
    seen, out, old = set(), [], None
    for x in L:
        new = {l.strip() for c in x.did for l in c['result'].splitlines() if l.strip() and not META.match(l.strip())} - seen; seen |= new; files = {str(p.relative_to(x.dir / 'box')): p.read_bytes() for p in sorted((x.dir / 'box').rglob('*')) if p.is_file() and not p.is_symlink()}; now = (files, x.tasks); out.append(bool(x.did) and not new and now == old); old = now
    return out
def stale(st, since):
    """Rules version 2: 5 of the last 6 turns brought nothing. (the state before the first of them, has the job changed any file so far) or None. Turns up to `since` were dealt with already."""
    L = st.line(); d = dull(L); w = [i for i in range(max(1, len(L) - LAST, since), len(L)) if d[i]]
    if len(L) - 1 < LAST or len(w) < DULL: return None
    files = lambda x: {str(p.relative_to(x.dir / 'box')): p.read_bytes() for p in (x.dir / 'box').rglob('*') if p.is_file() and not p.is_symlink()}; return L[w[0]].parent, files(st) != files(L[0])
def begin(out, task):
    """The box, the model (loaded, so that the clock does not count it) and the start of the job."""
    out = Path(out); out.mkdir(parents=True); E = joined.H.parent; J = joined.Joined(live.Socrates(os.environ['SOCRATES']), out / 'work', Journal(out / 'receipts')); F = E / f'errands/collect/{task}.files'; request = E / f'errands/collect/{task}.txt'; web = task == 'netbsd' or (E / f'fresh/jobs/{task}/web').exists(); system = (E / 'vibe/meow-files-system.txt').read_text()
    if (E / 'fresh/jobs' / task).is_dir(): F, request = E / f'fresh/jobs/{task}/files', E / f'fresh/jobs/{task}/prompt.txt'
    if web: old = 'There is no network; work with what is installed.'; assert old in system; request = E / 'netbsd/prompt.txt' if task == 'netbsd' else request; J.online(); system = system.replace(old, 'The network is available.')
    if task == 'elephant': F, request, J.fixed = out / 'given', E / 'elephant/prompt.txt', ('tower-of-the-elephant.txt',); F.mkdir(); (F / J.fixed[0]).write_bytes((E / 'elephant' / J.fixed[0]).read_bytes())
    st = J.begin('b0:0', system, request.read_text().strip(), F if F.exists() else None); J.s.tokens('ready'); return J, st, web
def sums(costs):
    """Where the time of all turns went, given-up ones included; and what the kept states saved. `again`: words read although an earlier prompt of this run had them."""
    R = [(c, c['reading']) for c in costs]; why = sorted({x['why'] for _, x in R}); return dict(written=sum(c['written'] for c in costs), read=sum(c['read'] for c in costs), before=round(sum(c['before'] for c in costs), 1), write=round(sum(c['write'] for c in costs), 1), tools=round(sum(c['tools'] for c in costs), 1), peak=max([c['prompt'] + c['written'] for c in costs] or [0]), packed=[c['packed'] for c in costs if c['packed']],
        states=dict(by_reason={w: dict(turns=sum(x['why'] == w for _, x in R), read=sum(c['read'] for c, x in R if x['why'] == w), seconds=round(sum(c['before'] for c, x in R if x['why'] == w), 1)) for w in why}, hits=sum(x['shared'] >= joined.BATCH and not x['again'] for _, x in R), misses=sum(x['again'] > 0 for _, x in R), again=sum(x['again'] for _, x in R), again_seconds=round(sum(c['before'] * x['again'] / max(c['read'], 1) for c, x in R), 1), most_bytes=max([x['most'] or 0 for _, x in R] or [0]), evicted=max([x['evicted'] or 0 for _, x in R] or [0])))
def main(out, task, seed, rules=VERSION):
    """rules: 0 none, he works alone; 1 as frozen; 2 as 1, and `stale`."""
    out = Path(out); J, st, web = begin(out, task); root = st; story = task == 'elephant'; t0 = time.monotonic(); gone = lambda: time.monotonic() - t0
    S = seat.Seat(J, [st], task, out); S.started = 0; how, thought, sd = 'RF', '', seed; n = k = 0; used = []; H, costs = [], []; end = ''; tried = {}; since = 0; asked = []; would = None
    while not end:
        if gone() >= SECONDS: end = 'deadline'; break
        if len(costs) >= TURNS: end = 'turns'; break
        k += 1
        if J.net: J.net.turn = f'b{n}:{k}'
        st = J.turn(st, f'b{n}:{k}', sd, seat.REG['strategies'][how]['choice'], how == 'R5', thought, t0 + SECONDS); thought = ''; costs.append(st.cost); print(time.strftime('%T'), st.name, round(gone()), st.cost['prompt'], st.cost['written'], st.end, [(c['name'], not bad(c)) for c in st.did], file=sys.stderr, flush=True)
        if st.end == 'deadline': end = 'deadline'; break
        if st.end == 'answered': end = 'answered'; break
        f = failure(J.given, st) if rules else None; s = stale(st, since) if not f and not would else None
        if rules < 2:   # written down, nothing more: from here on version 2 would do something else
            if s and not would: would = dict(at=st.name, second=round(gone(), 1), ask=s[1])
            s = None
        if s and s[1] and not asked:   # there is a result: is he done?
            asked.append(dict(at=st.name, second=round(gone(), 1))); M, mem = list(st.messages), joined.copy.deepcopy(st.memory); M[-1] = dict(M[-1], _note=ASK); mem.journal[-1] = dict(mem.journal[-1], _note=ASK); st = replace(st, messages=tuple(M), memory=mem, head=J.j.add('asked', st.head, note_blob=J.j.blob(ASK))); since = len(st.line()); print('   asked', asked[-1], file=sys.stderr, flush=True); continue
        if s: f = 'stale', s[0]
        if not f: continue
        kind, at = f; N = tried.setdefault(kind, [])   # by kind for the whole job, so that the same strategy does not come first again at every new place
        if len(N) >= TRIES or sum(map(len, tried.values())) >= 24: end = f'given up: {kind}'; break
        order = ['R0'] if kind == 'stale' and not at.parent else [x for x in ORDER[kind] if not web or not (x == 'R7' or x == 'R2' and not first(st, at, kind))]   # R7's note is about files, and R2 to the start would be R0
        for x in set(ORDER[kind]) - set(order): J.j.add('refused', st.head, failure=kind, strategy=x, why='its note is about files' if x == 'R7' else 'the place is the start of the job')
        names = [x for x in order if x not in N]; name = names[0] if names else order[len(N) % len(order)]; N.append(name); to = root if name == 'R0' else (first(st, at, kind) if web else clean(st, at)) if name == 'R2' else at
        n += 1; k = 0; note = None
        if name == 'R6': S.now = st; note = S.facts(to)
        if name == 'R7': note = 'Note from the runtime. An earlier try was undone. ' + seat.REG['plan']['text']
        M, mem = list(to.messages), to.memory
        if note: M[-1] = dict(M[-1], _note=note); mem = joined.copy.deepcopy(mem); mem.journal[-1] = dict(mem.journal[-1], _note=note)
        sd = seed * 1000 + n; how = 'RF' if name in ('R0', 'R2', 'R6', 'R7') else name; gave_up = len([x for x in st.line() if x.name not in {y.name for y in to.line()}]); head = J.j.add('rewind', to.head, failure=kind, strategy=name, registry=seat.REG['version'], rules=rules, left=st.head, at=to.name, seed=sd, branch=f'b{n}', note_blob=J.j.blob(note) if note else None); H.append(dict(branch=f'b{n}', kind=kind, strategy=name, left=st.name, at=to.name, back=gave_up, seed=sd, second=round(gone(), 1))); print('   rewind', H[-1], file=sys.stderr, flush=True)
        since = 0; st = replace(to, name=f'b{n}:0', messages=tuple(M), memory=mem, parent=to.parent, head=head)   # stands where `to` stood
    seconds = round(gone(), 1); g = ('not graded here', []) if story or web or (joined.H.parent / 'fresh/jobs' / task).is_dir() else seat.grade(task, st, out / 'graded'); late = end != 'answered' or seconds > SECONDS
    fresh = (joined.H.parent / 'fresh/jobs' / task).is_dir()
    if fresh: sys.path.insert(0, str(joined.H.parent / 'fresh')); import judge; g = judge.grade(task, st.dir / 'box', st.messages[-1].get('content') or '' if st.end == 'answered' else '')
    row = dict(task=task, seed=seed, rules=rules, asked=asked, would=would, end=end, grade=g, right=g[0] == 'right' and not late, seconds=seconds, turns=len(costs), calls=sum(len(x.did) for x in st.line()), rewinds=H, last=st.name, **sums(costs), given_up=len(costs) - len([x for x in st.line() if x.did or x.end]), answer=st.messages[-1].get('content', '')[:2000], machine=os.environ.get('MACHINE', '?'), receipt=st.head); (out / 'row.json').write_text(json.dumps(row, indent=1)); print(json.dumps({k: row[k] for k in ('task', 'end', 'right', 'grade', 'seconds', 'turns', 'peak', 'rewinds')}))
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], int(sys.argv[3]), *map(int, sys.argv[4:5]))
