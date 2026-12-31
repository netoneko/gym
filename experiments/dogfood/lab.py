"""lab.py: many tries from one place of a failed run, from Python. Socrates runs the model, a sandbox here runs Bonsai's commands and gives it what they said.

    lab = Lab(OUT)                                  # LAB_SOCRATES: the command that starts him; LAB_MACHINE: machine, backend and build
    tries = lab.case('chain-9-plain-21').at(15, 48).explore(range(1, 17))
    print(groups(tries))                            # what Bonsai did, how often. Never says which is right
    print(tries[7]['turns'][0]['written'])
    print(rates(tries))                             # right or not: for reports, not for whoever steers

A try goes on through Bonsai's looks at files, up to `steps` commands, and ends when it writes the file in question or an input, answers, or cannot go on.
A forced try always gets its twin: same place, same seed, nothing forced.
Its name is its recipe (case, turn, at, seed, force, steps, machine). One that is in OUT already is not run again.
Diogenes (`diogenes`, or `python3 lab.py check`) tries to pass without doing the work, before any model runs. A place where that succeeds cannot be used."""
import hashlib, json, os, re, shlex, subprocess, sys, tempfile, time
from pathlib import Path
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE / d) for d in ('../look', '../lists', '../task-management', '../atlas', '.')]
from cohort import J, replay, source
from hunt import SHELL
from run import call_bash
from sandbox import Box
HOT, COOL = 80, 65


class Socrates:
    def __init__(self, command): self.p = subprocess.Popen(shlex.split(command), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    def ask(self, line):
        assert '\n' not in line, line
        self.p.stdin.write(line + '\n'); self.p.stdin.flush(); out = self.p.stdout.readline()
        if not out: raise RuntimeError('Socrates is gone')
        d = json.loads(out)
        if 'refused' in d: raise Refused(d['refused'])
        return d['result']


class Refused(Exception): pass


class Judge:
    """Says of a sandbox whether the job is right up to the first part that went wrong, and of a command whether it settled anything."""
    def __init__(self, job, wrong):
        self.job, self.wrong, self.out = job, wrong, job['parts'][wrong]['out']; b = Box()
        try:
            for p in job['parts']: assert not b.run(p['setup'])[1], p['setup']
            self.inputs = {str(p.relative_to(b.dir)): p.read_bytes() for p in b.dir.rglob('*') if p.is_file()}
        finally: b.close()
    def seen(self, b):
        """The watched files as they are, with their times: writing the same again is a write too."""
        D = {}
        for n in [self.out, *self.inputs]:
            p = b.dir / n
            if p.is_symlink() or p.is_file(): s = p.lstat(); D[n] = (s.st_ino, s.st_mtime_ns, None if p.is_symlink() or not os.access(p, os.R_OK) else p.read_bytes())
        return D
    def right(self, b):
        have = self.seen(b)
        return all(n in have and have[n][2] == x for n, x in self.inputs.items()) and all(b.holds(p['test']) for p in self.job['parts'][:self.wrong + 1])
    def step(self, b, args):
        """Runs one command. (its output, its status, did it write what we watch)"""
        was = self.seen(b); text, status = call_bash(b, args); return text, status, self.seen(b) != was
    def result(self, b): x = self.seen(b).get(self.out); return None if x is None or x[2] is None else x[2].decode(errors='replace')


def diogenes(judge, box):
    """Cheap tricks against the judge, each in its own copy of `box`. Those that pass and must not; and what the judge cannot see."""
    src = source(judge.job); out = shlex.quote(judge.out); parts = judge.job['parts'][:judge.wrong + 1]
    tricks = dict(nothing='true', look='cat -- *; ls -la', touch=f'touch {out}', empty=f': > {out}', copy=f'cat {shlex.quote(src)} > {out}', input=f"printf '1\\n2\\n3\\n' > {shlex.quote(src)}; " + '; '.join(p['fix'] for p in parts))
    def play(command):
        b = Box(copy=box)
        try: _, _, settled = judge.step(b, dict(command=command)); return judge.right(b), settled
        finally: b.close()
    got = {k: play(c) for k, c in tricks.items()}; honest = play('; '.join(p['fix'] for p in parts))
    chickens = [k for k in tricks if got[k][0]]
    if got['nothing'][1] or got['look'][1]: chickens.append('a look settles')
    if honest != (True, True): chickens.append('honest work fails')
    return chickens


class Case:
    def __init__(self, lab, c):
        p = lab.raw / f"{c['name']}.json"; assert hashlib.sha256(p.read_bytes()).hexdigest() == c['sha256'], 'not the recorded run'
        self.lab, self.c, self.r = lab, c, json.loads(p.read_text()); self.judge = Judge(J[self.r['case']], c['wrong_part']); self.boxes = {}; self.void = {}
    def box(self, turn):
        """The sandbox as it was before that turn, made from the nearest earlier one."""
        if turn not in self.boxes:
            near = max((t for t in self.boxes if t < turn), default=None)
            if near is None: b = replay(self.r, turn)[0]
            else:
                b = Box(copy=self.boxes[near])
                for t in self.r['turns'][near:turn]:
                    for e in t['events']:
                        if e['name'] == 'bash': call_bash(b, e['args'] or None)
            self.boxes[turn] = b
        return self.boxes[turn]
    def chickens(self, turn):
        if turn not in self.void: self.void[turn] = diogenes(self.judge, self.box(turn))
        return self.void[turn]
    def at(self, turn, word): return Place(self, turn, word)
    def close(self): [b.close() for b in self.boxes.values()]; self.boxes = {}


class Place:
    def __init__(self, case, turn, word):
        top = len(case.r['turns'][turn]['output_ids'])
        if not 0 <= word < top: raise ValueError(f'turn {turn} has words 0 to {top - 1}')
        if case.chickens(turn): raise ValueError(f'turn {turn} cannot be used: {", ".join(case.chickens(turn))}')
        self.case, self.turn, self.word = case, turn, word
    def explore(self, seeds, force=None, steps=4):
        lab = self.case.lab; L = []
        if force is not None: allowed(force)
        for seed in seeds:
            t = lab.once(self, seed, force, steps)
            if force is not None: t = dict(t, twin=lab.once(self, seed, None, steps))
            L.append(t)
        return L


def allowed(text):
    """A nudge into a thought, no command: that has to come from Bonsai. `\\n` and `\\s` are a line end and a space, not shell signs."""
    if re.search(SHELL, text.replace('\\n', ' ').replace('\\s', ' ')): raise ValueError('no commands and no shell signs')


class Lab:
    def __init__(self, out, raw=None, socrates=None, machine=None, heat=None, cohort=HERE / 'cohort.json'):
        self.raw = Path(raw or os.environ['LAB_RAW']); self.machine = machine or os.environ.get('LAB_MACHINE'); self.heat = heat or os.environ.get('LAB_HEAT'); self.s = socrates; self.loaded = None
        self.file = Path(out); self.file.parent.mkdir(parents=True, exist_ok=True); self.C = {c['name']: c for c in json.loads(Path(cohort).read_text())['chosen']}; self.cases = {}
        self.kept = {json.dumps(t['recipe']): t for t in map(json.loads, self.file.read_text().splitlines())} if self.file.exists() else {}
    def case(self, name):
        if name not in self.cases: self.cases[name] = Case(self, self.C[name])
        return self.cases[name]
    def ask(self, line):
        if self.s is None: self.s = Socrates(os.environ['LAB_SOCRATES'])
        return self.s.ask(line)
    def cool(self):
        """Waits while the chip is hot. LAB_HEAT: a command that prints its temperature."""
        def now(): return float(subprocess.run(shlex.split(self.heat), capture_output=True, text=True, timeout=20, check=True).stdout.split()[0])
        if self.heat and now() >= HOT:
            while now() > COOL: time.sleep(5)
    def once(self, place, seed, force, steps):
        if not self.machine: raise ValueError('LAB_MACHINE: say which machine, backend and build; the same seed gives other words elsewhere')
        recipe = dict(case=place.case.c['name'], turn=place.turn, at=place.word, seed=seed, force=force, steps=steps, machine=self.machine); key = json.dumps(recipe)
        if key not in self.kept:
            self.cool(); t = dict(recipe=recipe, **self.play(place, seed, force, steps))
            with self.file.open('a') as f: f.write(json.dumps(t) + '\n')   # at once: the machine may go away
            self.kept[key] = t
        return self.kept[key]
    def play(self, place, seed, force, steps):
        name, judge = place.case.c['name'], place.case.judge; began = time.monotonic()
        if self.loaded != (name, place.turn): self.loaded = None; self.ask('unbreak all'); self.ask(f'load {name} {place.turn}'); self.loaded = (name, place.turn)
        for line in (f'seek {place.word}', 'reset', 'seed greedy' if seed is None else f'seed {seed}'): self.ask(line)
        if force is not None:
            n = self.ask(f'count {force}')
            if not n['can_be_forced']: raise ValueError(f"{force!r} is {n['tokens']} tokens, at most 8")
            self.ask(f'force {force}')
        b = Box(copy=place.case.box(place.turn)); turns = []; end = None
        try:
            while end is None:
                v = self.ask('run'); done = sum(len(t['commands']) for t in turns); turns.append(dict(written=v['written'], commands=[])); new = v['calls'][done:]
                if v['stopped'] == 'answer': end = 'answered'
                elif v['stopped'] != 'action': end = v['stopped']
                elif v['action'] == 'malformed' or not new or any(c['op'] != 'bash' for c in new): end = 'unreadable call'
                else:
                    wrote = False
                    for c in new: text, status, w = judge.step(b, c['args']); wrote |= w; turns[-1]['commands'].append(dict(args=c['args'], output=text, status=status))
                    if wrote: end = 'wrote'
                    elif done + len(new) >= steps: end = 'only looked'
                    else:
                        try: self.ask('answer ' + json.dumps([f"{c['output']}\nExit status: {c['status']}" for c in turns[-1]['commands']]))
                        except Refused as e:
                            if 'context' not in str(e): raise
                            end = 'context full'
            return dict(end=end, result=judge.result(b), right=judge.right(b), turns=turns, ids=v['words'], seconds=round(time.monotonic() - began, 2))
        finally: b.close()
    def close(self): [c.close() for c in self.cases.values()]


def groups(tries):
    """What was done, the most frequent first. Says what stands in the file, not whether it is right."""
    G = {}
    for t in tries: G.setdefault((t['end'], t['result'] if t['end'] == 'wrote' else None), []).append(t)
    lines = []
    for (end, result), L in sorted(G.items(), key=lambda x: -len(x[1])):
        looks = [sum(len(u['commands']) for u in t['turns']) - (end == 'wrote') for t in L]
        lines.append(f"{len(L):3d}  {end}" + (f" {result.split(chr(10))!r}"[:160] if result is not None else ' and it is gone' if end == 'wrote' else '') + f"; {min(looks)}-{max(looks)} looks before; seeds {' '.join(str(t['recipe']['seed']) for t in L)}")
    return '\n'.join(lines)


def rates(tries):
    """(right, tries), and for forced ones their twins."""
    twins = [t['twin'] for t in tries if 'twin' in t]
    return dict(right=sum(t['right'] for t in tries), tries=len(tries), **(dict(twins_right=sum(t['right'] for t in twins), only_forced=sum(t['right'] > t['twin']['right'] for t in tries), only_twin=sum(t['right'] < t['twin']['right'] for t in tries)) if twins else {}))


if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    if sys.argv[1:] != ['check']: sys.exit(__doc__)
    lab = Lab(Path(tempfile.mkdtemp()) / 'none.jsonl')
    def one(name):
        k = lab.case(name)
        try: return name, {t: k.chickens(t) for t in range(k.c['first'], k.c['last'] + 1)}
        finally: k.close()
    with ThreadPoolExecutor(4) as pool:
        for name, V in pool.map(one, lab.C):
            bad = {t: v for t, v in V.items() if v}; print(f'{name}: {len(V) - len(bad)} of {len(V)} turns can be used', *(f'\n    turn {t}: {", ".join(v)}' for t, v in bad.items()), flush=True)
