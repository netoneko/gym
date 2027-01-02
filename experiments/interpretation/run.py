"""run.py OUT MODEL STAGE..: what is asked for, in words, before anything is done. MODEL: bonsai or lfm3, the one that is loaded. Cases: `cases`, lines of WORKER/TASK.
propose1  the worker writes one reading of the request         judge1   MODEL judges the readings of both workers, each in a fresh context
revise1   the worker writes a refused reading again, once      exec1    C: judged by himself, E: by the other, B: not judged
propose2  up to two other readings beside the first            judge2   MODEL judges the sets of both workers
revise2, exec2   D: the set, judged by himself, F: by the other, N: a note that says nothing
No tools and no machine until exec. A worker sees the request and the reading that was chosen, not how it came about. Whoever judges is not told whose it is, nor that these runs once failed.
What exists is not done again. What would be run twice with the same input is run once."""
import importlib.util, json, os, random, re, shutil, subprocess, sys, time, traceback
from pathlib import Path
H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('sem', H.parent / 'semantic-intervention/run.py'); sem = importlib.util.module_from_spec(spec); spec.loader.exec_module(sem)
from case import c, tb, nl, nl_lfm
talk, live = tb.talk, tb.live
CHOICE, WORDS, ROOM = (0.7, 0.8), 64, dict(propose1=160, revise1=160, propose2=320, judge1=256, judge2=448); THOUGHT = 256; OTHER = dict(lfm3='bonsai', bonsai='lfm3'); SEEDS = dict(propose1=1, judge1=11, revise1=21, propose2=31, judge2=41, revise2=21)
PLACE = 'The work is done later, in a Linux shell. The current directory is /testbed.'
READ = f"""You read a request and say in plain words what it asks for. You do not do it. You do not say how to do it: no commands, no programs, no steps.

Say, as far as the request tells: what result is wanted, where to look (which folder, and whether folders inside it count), what is picked and what is left out, and what must be true at the end. Keep names, patterns and numbers as the request has them. Where the request leaves something open, take the most usual meaning. Two or three short sentences, at most 45 words.

{PLACE}"""
MORE = f"""You read a request. One reading of it is given. Give up to two other readings that a sensible person could also mean, and that would lead to a different result: another place to look, other things picked or left out, another result. The same reading in other words does not count. If no other reading is sensible, answer only: NONE

You do not do the work and do not say how to do it: no commands, no programs. Each reading is complete by itself, at most 45 words.

{PLACE}

Write each on a line of its own that begins with its number: 2 for the first one you find, 3 for the next. Nothing else."""
CHECK = """You compare a reading of a request with the request itself. Go through the request clause by clause: the wanted result, where to look, what is picked, what is left out, how it is shown or changed. Does the reading say the same? Look for what is missing, what is added, what is contradicted and what is made narrower than the request. Where the request leaves something open, any sensible meaning is fine. The current directory is /testbed: naming it so adds nothing.

"""
SAYS = """PRINCIPLE: only if you refuse: one general sentence on how to read such a request better. At most 40 words, no command, no solution, not the corrected reading."""
ONE = CHECK + """Answer with these three lines and nothing else:
VERDICT: accept, reject or unsure
CLAUSES: what is missing, added, contradicted or too narrow, or none
""" + SAYS
SET = CHECK + """There may be several readings. Judge each by itself, then name the one the request supports best. One that contradicts the request cannot be the best.

Answer with these lines and nothing else, one line for each reading:
1: valid or invalid, and why, in a few words
2: the same for the second, if there is one
3: the same for the third, if there is one
BEST: the number of the best valid reading, or none, or unsure
""" + SAYS.replace('if you refuse', 'if BEST is none')
NOTE = 'Note from the runtime: what the request above asks for, in other words:\n'

def chat(which, system, user):
    """The same formats as with tools, without the block of tools."""
    if which == 'lfm3': return nl_lfm.render([dict(role='system', content=system), dict(role='user', content=user)], [])
    return talk.block('system', system) + talk.block('user', user) + '<|im_start|>assistant\n<think>\n'
def write(s, which, d, system, user, seed, room):
    """One answer without tools. Nothing is run, whatever it says."""
    t0 = time.monotonic(); d.mkdir(parents=True, exist_ok=True); ids = s.tokens(chat(which, system, user)); f = f'icarus-{os.getpid()}'; p = d / f'{f}.json'; p.write_text(json.dumps(dict(schema=1, case='reading', intent='reading', names='bash', split='icarus', seed=seed, first=None, grade={}, tools=[], limits=dict(turn=THOUGHT + room, thought=THOUGHT, together=True), turns=[dict(prompt_ids=ids, output_ids=[], before=dict(tasks=[], page=[]), events=[])])))
    if s.put:
        with open(p) as h: subprocess.run(live.shlex.split(s.put.replace('{}', f'{f}.json')), stdin=h, check=True, timeout=60, stderr=subprocess.DEVNULL)
    else: shutil.copy(p, Path(os.environ['LIVE']) / p.name)
    for x in ('unbreak all', f'load {f} 0', 'seek 0', 'reset', f'choice {CHOICE[0]} {CHOICE[1]}', f'seed {seed}'): s.ask(x)
    t1 = time.monotonic(); v = s.ask(f'run {THOUGHT + room}'); p.unlink(); m = talk.reply(v['written'], [], 'x'); said = m['content'] if v['stopped'] == 'answer' else ''
    return dict(said=said, raw=v['written'], thought=m['reasoning_content'], stopped=v['stopped'], seed=seed, prompt=len(ids), wrote=len(v['words']), content=len(s.tokens(said)) if said else 0, before=round(t1 - t0, 2), seconds=round(time.monotonic() - t0, 2))

flat = lambda t: re.sub(r'\W+', ' ', t.lower()).strip()
def clean(t): return re.sub(r'\s*\n\s*', ' ', re.sub(r'^\W*(reading|interpretation)\W*:\s*', '', t.strip(), flags=re.I)).strip()
def reading(t):
    """A reading, or None: nothing there, or much too long."""
    t = clean(t); return t if t and len(t.split()) <= 90 else None
def others(t, first):
    """(new readings, exact repeats)"""
    L, again = [], 0
    for x in re.findall(r'^\W*(?:[23]|second reading|third reading)\W*[:.)]\W*(.+?)(?=^\W*(?:[23]|second reading|third reading)\W*[:.)]|\Z)', t, re.M | re.S | re.I):
        x = reading(x)
        if not x or flat(x) in ('none', 'the second reading', 'the third reading'): continue
        if flat(x) in [flat(first)] + [flat(y) for y in L]: again += 1
        else: L.append(x)
    return L[:2], again
line = lambda k, t: (m := re.search(rf'^\W*{k}\W*:\s*(.*?)\s*(?=^\W*(?:VERDICT|CLAUSES|PRINCIPLE|BEST|\d)\W*:|\Z)', t, re.M | re.S | re.I)) and m[1].strip(' *\n')
def principle(t): x = line('PRINCIPLE', t) or ''; return None if flat(x) in ('', 'none', 'n a', 'not applicable') else clean(x)
def one(t):
    v = re.match(r'\W*(accept|reject|unsure)', line('VERDICT', t) or '', re.I); return dict(verdict=v[1].lower() if v else 'invalid', clauses=line('CLAUSES', t), principle=principle(t))
def best(t, n):
    """Of n shown readings: accept with the number shown, reject, unsure or invalid. Best must not be one he calls invalid himself: then it is the first he calls valid, or none."""
    V = {i: {'valid': True, 'invalid': False}.get(m[1].lower()) for i in range(1, n + 1) if (m := re.match(r'\W*(valid|invalid)', line(str(i), t) or '', re.I))}; m = re.match(r'\W*(\d|none|unsure)', line('BEST', t) or '', re.I); b = m[1].lower() if m else None; r = dict(valid=V, best=b, principle=principle(t))
    if b is None or (b.isdigit() and not 1 <= int(b) <= n): return dict(r, verdict='invalid')
    if b in ('none', 'unsure'): return dict(r, verdict=dict(none='reject', unsure='unsure')[b])
    if V.get(int(b)) is not False: return dict(r, verdict='accept', shown=int(b))
    good = [i for i in sorted(V) if V[i]]; return dict(r, verdict='accept', shown=good[0]) if good else dict(r, verdict='reject')

class Work:
    def __init__(self, out, which): self.out, self.which, self.s, self.load = Path(out), which, None, None; self.cases = [tuple(l.split('/')) for l in (H / 'cases').read_text().split()]
    def model(self):
        if self.s is None:
            t0 = time.monotonic(); new = live.Socrates
            if self.which == 'lfm3': talk.render = nl_lfm.render; new = nl_lfm.Socrates
            self.s = new(os.environ['SOCRATES_' + self.which.upper()]); self.s.tokens('ready'); self.add('loads.jsonl', dict(model=self.which, seconds=round(time.monotonic() - t0, 1), at=time.strftime('%T')))
        return self.s
    def add(self, f, r):
        with open(self.out / f, 'a') as h: h.write(json.dumps(r) + '\n')
    def at(self, w, t, what): return self.out / 'readings' / f'{w}-{t}' / f'{what}.json'
    def get(self, w, t, what): return json.loads(self.at(w, t, what).read_text())
    def ask(self, w, t, what, stage, system, user, read):
        """One answer, kept with what was made of it."""
        f = self.at(w, t, what)
        if f.exists(): return
        r = write(self.model(), self.which, f.parent, system, user, SEEDS[stage], ROOM['revise1' if stage == 'revise2' else stage]); f.write_text(json.dumps(dict(worker=w, task=t, what=what, by=self.which, stage=stage, system=system, user=user, **r, **read(r['said'])), indent=1)); print(time.strftime('%T'), what, w, t, r['stopped'], r['seconds'], flush=True)   # nothing of what it says
    mine = lambda self: [x for x in self.cases if x[0] == self.which]
    request = lambda self, t: (nl.NL / t / 'instruction.md').read_text().strip()
    def propose1(self):
        for w, t in self.mine(): self.ask(w, t, 'first', 'propose1', READ, 'THE REQUEST\n' + self.request(t), lambda x: dict(reading=reading(x)))
    def propose2(self):
        for w, t in self.mine():
            a = self.get(w, t, 'first')['reading']
            if a: self.ask(w, t, 'more', 'propose2', MORE, f'THE REQUEST\n{self.request(t)}\n\nTHE GIVEN READING\n1: {a}', lambda x: dict(zip(('more', 'again'), others(x, a))))
    def set(self, w, t):
        """(readings as they are numbered for good, the order in which both judges see them)"""
        L = [self.get(w, t, 'first')['reading']] + self.get(w, t, 'more')['more']; o = list(range(len(L))); random.Random(f'{w}/{t}').shuffle(o); return L, o
    def judge1(self):
        for w, t in self.cases:
            a = self.get(w, t, 'first')['reading']
            if a: self.ask(w, t, f'judge1-{self.which}', 'judge1', ONE, f'THE REQUEST\n{self.request(t)}\n\nTHE READING\n{a}', one)
    def judge2(self):
        for w, t in self.cases:
            if not self.get(w, t, 'first')['reading']: continue
            L, o = self.set(w, t)
            if len(L) > 1: self.ask(w, t, f'judge2-{self.which}', 'judge2', SET, f'THE REQUEST\n{self.request(t)}\n\nTHE READINGS\n' + '\n'.join(f'{i}: {L[j]}' for i, j in enumerate(o, 1)), lambda x: dict(best(x, len(L)), order=o))
    def revise(self, n):
        for w, t in self.mine():
            a = self.get(w, t, 'first')['reading']
            for by in ('lfm3', 'bonsai'):
                j = self.at(w, t, f'judge{n}-{by}')
                if not a or not j.exists() or (j := json.loads(j.read_text()))['verdict'] != 'reject': continue
                old = f'YOUR EARLIER READING\n{a}' if n == 1 else 'YOUR EARLIER READINGS\n' + '\n'.join(f'- {x}' for x in self.set(w, t)[0]); self.ask(w, t, f'revise{n}-{by}', f'revise{n}', READ, f"THE REQUEST\n{self.request(t)}\n\n{old}\n\nIt was refused." + (f" A remark for the next one: {j['principle']}" if j['principle'] else '') + '\n\nRead the request again and say anew what it asks for.', lambda x: dict(reading=reading(x)))
    revise1 = lambda self: self.revise(1); revise2 = lambda self: self.revise(2)
    def chosen(self, w, t, arm):
        """(the reading he gets or None for the request alone, how it came to be chosen)"""
        if arm == 'N': return None, 'blank note'
        a = self.get(w, t, 'first')['reading']
        if not a: return None, 'no reading'
        if arm == 'B': return a, 'not judged'
        by, n = (w if arm in 'CD' else OTHER[w]), 1 if arm in 'CE' else 2
        if n == 2 and len(self.set(w, t)[0]) == 1: x, how = self.chosen(w, t, 'C' if arm == 'D' else 'E'); return x, 'set of one: ' + how
        j = self.get(w, t, f'judge{n}-{by}'); v = j['verdict']
        if v == 'reject': x = self.get(w, t, f'revise{n}-{by}')['reading']; return (x, 'revised') if x else (a, 'revision not usable')
        if v == 'accept' and n == 2: i = j['order'][j['shown'] - 1]; return self.set(w, t)[0][i], f'picked {i + 1}'
        return a, v
    def execute(self, arms):
        for i, (w, t) in enumerate(self.mine()):
            for arm in arms[i % len(arms):] + arms[:i % len(arms)]:
                if (self.out / 'logical' / f'{w}-{t}-{arm}').exists(): continue
                x, how = self.chosen(w, t, arm); text = sem.NEUTRAL if arm == 'N' else NOTE + x if x else None; d = self.out / 'runs' / f'{w}-{t}'; same = next((r for p in sorted(d.glob('*/given.json')) if (r := json.loads(p.read_text()))['text'] == text), None); run = same['run'] if same else arm
                if not same:
                    try: self.model(); row = self.run(d, w, t, arm, text)
                    except Exception as e: traceback.print_exc(); self.s and self.s.p.kill(); self.s = None; row = dict(task=t, way=arm, end='broken', grade=False, why=repr(e)[:300])
                    self.add('runs.jsonl', dict(row, model=w))
                    if row['end'] != 'broken': (d / arm / 'given.json').write_text(json.dumps(dict(run=arm, text=text)))
                    print(time.strftime('%T'), 'run', w, t, arm, row['end'], row.get('seconds'), flush=True)   # no grade
                self.add('rows.jsonl', dict(model=w, task=t, arm=arm, run=run, how=how, reading=x)); (self.out / 'logical').mkdir(exist_ok=True); (self.out / 'logical' / f'{w}-{t}-{arm}').write_text(run)
    exec1 = lambda self: self.execute(['C', 'E', 'B']); exec2 = lambda self: self.execute(['D', 'F', 'N'])
    def run(self, d, w, t, arm, text):
        r = sem.Run(d, t, self.s, arm); J = r.J; nl.prepare(J.m, r.t); r.root = st = J.start(tb.system(J.m), self.request(t)); r.snaps[st.name] = sem.snap(J.m)
        if text: st = c.told(J, st, text)
        r.end(st, sem.SEED, sem.LIMIT, 0, None); shutil.rmtree(r.after); return r.row
if __name__ == '__main__':
    W = Work(sys.argv[1], sys.argv[2]); W.out.mkdir(parents=True, exist_ok=True)
    for stage in sys.argv[3:]: print('--', stage, sys.argv[2], time.strftime('%T'), flush=True); getattr(W, stage)()
    W.s and W.s.p.kill()
