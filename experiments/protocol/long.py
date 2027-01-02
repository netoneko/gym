"""long.py OUT ARM SEED TASK..: Bonsai on tasks of Terminal-Bench 2 in the contract. ARM: D, or DW1 (and the early stop at 1,024 tokens). Version 1's steps back for repeats and for the same error stay, as in tb.py; malformed and too long turns are the contract's: another seed, eight at most. The task's own time, its own tests in the same machine."""
import copy, json, os, re, sys, time, tomllib, traceback
from dataclasses import replace
from pathlib import Path
import contract as c
from contract import tb, joined
c.FAULTS = 8
class Long(c.Contract):
    choice = (0.7, 0.8); ends = ('done',)
    def turn(self, st, name, seed, choice=None, **k): return super().turn(st, name, seed, self.choice, **k)
def steps(J, root, seed, Hs, tried=None):
    """Version 1 between turns: tb.main's for the two kinds that come from what ran."""
    tried, seen = {} if tried is None else tried, [None]
    def before(st, k, left):
        if st is seen[0] or not st.did: return None
        seen[0] = st; f = tb.solve.failure((), st)
        if not f or f[0] not in ('repeats', 'failing'): return None
        kind, at = f; N = tried.setdefault(kind, [])
        if len(N) >= tb.solve.TRIES: return None
        order = [x for x in tb.ORDER[kind] if x != 'R2' or tb.solve.first(st, at, kind)]; names = [x for x in order if x not in N]; name = names[0] if names else order[len(N) % len(order)]; N.append(name); to = root if name == 'R0' else tb.solve.first(st, at, kind) if name == 'R2' else at
        mem = copy.deepcopy(to.memory); now = tb.manifest(J.m.cwd, J.m.real); note = tb.left(now, mem, J.m.cwd); mem.now = now; M = list(to.messages); M[-1] = dict(M[-1], _note=note); mem.journal[-1] = dict(mem.journal[-1], _note=note); sd = seed * 1000 + 500 + len(Hs); J.choice = tuple(tb.seat.REG['strategies'][name if name == 'R4' else 'RF']['choice'])
        Hs.append(dict(kind=kind, strategy=name, left=st.name, at=to.name, seed=sd, remaining=round(left))); print('   step back', Hs[-1], file=sys.stderr, flush=True)
        return replace(to, name=f'{to.name}/{len(Hs)}', messages=tuple(M), memory=mem, parent=to.parent, head=J.j.add('rewind', to.head, failure=kind, strategy=name, left=st.head, at=to.name, seed=sd, note_blob=J.j.blob(note), machine='stays')), sd
    return before
def run(out, task, seed, model, arm):
    out.mkdir(parents=True); T = tomllib.loads((tb.TB / 'repo' / task / 'task.toml').read_text()); limit = T['agent']['timeout_sec']; J = Long(model, out / 'work', tb.Journal(out / 'receipts'), task); joined.TOOLS = TOOLS + [c.DONE]; root = J.start(c.system(tb.system(J.m)), (tb.TB / 'repo' / task / 'instruction.md').read_text().strip()); model.tokens('ready'); Hs = []
    say = lambda s, at: print(time.strftime('%T'), s.name, at, s.cost['prompt'], s.cost['written'], s.end, [(x['name'], not tb.solve.bad(x)) for x in s.did], file=sys.stderr, flush=True)
    try: r = c.go(J, root, seed, limit, True, dict(D=None, DW1=1024)[arm], say, steps(J, root, seed, Hs)); reward, said = J.m.grade(task)
    except RuntimeError as e:
        if 'machine went down' not in str(e): raise
        r = dict(end='machine down', answer='', seconds=None, costs=[], dropped=[], events=[], saved=[]); reward, said = None, str(e)
    C = r['costs']; (out / 'tests.txt').write_text(said); row = dict(task=task, arm=arm, seed=seed, limit=limit, end=r['end'], reward=reward, seconds=r['seconds'], turns=len(C), written=sum(x['written'] for x in C), read=sum(x['read'] for x in C), dropped=r['dropped'], events=r['events'], rewinds=Hs, tests=re.findall(r'^(PASSED|FAILED|ERROR) (\S+)', said, re.M), answer=r['answer'][:2000], saved=[s[:1500] for s in r['saved']], machine=os.environ.get('MACHINE', '?')); (out / 'row.json').write_text(json.dumps(row, indent=1))
    try: J.m.down()
    except Exception: J.m.p.kill()
    return row
TOOLS = list(joined.TOOLS)
if __name__ == '__main__':
    out, arm, seed, model = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), None; out.mkdir(parents=True, exist_ok=True)
    for t in sys.argv[4:]:
        if (out / t).exists(): continue
        try: model = model or tb.live.Socrates(os.environ['SOCRATES_BONSAI']); r = run(out / t, t, seed, model, arm)
        except Exception as e: traceback.print_exc(); model and model.p.kill(); model = None; r = dict(task=t, arm=arm, end='broken', why=repr(e)[:300])
        with open(out / 'rows.jsonl', 'a') as f: f.write(json.dumps(r) + '\n')
