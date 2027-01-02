"""run.py OUT MODEL ARM SEED TASK..: short tasks of the 63 in the contract. MODEL: bonsai or lfm3. ARM: 0 (as nl.py), D (done), DN (and a note when words without a tool are dropped), DW1 (D and the early stop at W1 tokens, 1,024), DE (D and error(reason): once he gets another way, see `recover`; a second error ends the run). Graded as nl.py does: by the last output and the files. `passed` needs an end he chose (answered, done); `grade` is the same without that."""
import json, os, shutil, subprocess, sys, time, traceback
from pathlib import Path
import contract as c
from contract import tb, joined
import nl, nl_lfm
ARMS = {'0': (False, None), 'D': (True, None), 'DN': (True, None), 'DW1': (True, int(os.environ.get('W1', '1024'))), 'DE': (True, None)}
def recover(J, st, reason):
    """error(reason): back to before the first call that failed, else to the start, with his reason and what the attempt left behind. The reason is passed on, not believed."""
    L = st.line(); to = next((x.parent for x in L[1:] if any(tb.solve.bad(y) for y in x.did if y['name'] in ('bash', 'python'))), L[0]); note = tb.left(tb.manifest(J.m.cwd, J.m.real), to.memory, J.m.cwd) + f' It was given up with this reason: {reason[:400]}\nTake another way.'; return c.told(J, to, note)
def run(out, name, seed, model, arm):
    protocol, w1 = ARMS[arm]; t = nl.NL / name; out.mkdir(parents=True); J = c.Contract(model, out / 'work', tb.Journal(out / 'receipts'), 'nl'); J.ends = ('done', 'error') if arm == 'DE' else ('done',); nl.prepare(J.m, t); text = tb.system(J.m); joined.TOOLS = TOOLS + [c.DONE] * protocol + [c.ERROR] * (arm == 'DE')
    st = J.start(c.system(text, arm == 'DE') if protocol else text, (t / 'instruction.md').read_text().strip()); model.tokens('ready'); say = lambda s, at: print(time.strftime('%T'), name, s.name, at, s.cost['prompt'], s.cost['written'], s.end, [(x['name'], not tb.solve.bad(x)) for x in s.did], file=sys.stderr, flush=True)
    r = c.go(J, st, seed, nl.LIMIT, protocol, w1, say, tell=arm == 'DN'); errors = []
    if r['end'] == 'error':
        errors = [dict(reason=J.said, second=r['seconds'], turn=len(r['costs']))]; a = r; r = c.go(J, recover(J, a['state'], J.said), seed * 1000 + 900, nl.LIMIT - a['seconds'], protocol, w1, say); errors += [dict(reason=J.said, second=a['seconds'] + r['seconds'])] if r['end'] == 'error' else []; r.update(costs=a['costs'] + r['costs'], dropped=a['dropped'] + r['dropped'], events=a['events'] + r['events'], saved=a['saved'] + r['saved'], seconds=round(a['seconds'] + r['seconds'], 1))
    st = r['state']; O = [nl.text(x['result']) for s in st.line() for x in s.did if x['name'] in ('bash', 'python')]; grade = nl.score(J.m, t, O[-1] if O else ''); own = r['end'] in ('answered', 'done'); C = r['costs']
    row = dict(task=name, model=MODEL, seed=seed, arm=arm, end=r['end'], passed=grade and own, grade=grade, any=grade or any(nl.score(J.m, t, o) for o in O[:-1]), reply=nl.score(J.m, t, r['answer']), seconds=r['seconds'], turns=len(C), calls=sum(len(s.did) for s in st.line()), written=sum(x['written'] for x in C), read=sum(x['read'] for x in C), errors=errors, dropped=r['dropped'], events=r['events'], most=max((x['written'] for x in C), default=0), last=(O[-1] if O else '')[:600], answer=r['answer'][:2000], saved=[s[:1500] for s in r['saved']], machine=os.environ.get('MACHINE', '?'), receipt=st.head)
    (out / 'row.json').write_text(json.dumps(row, indent=1)); J.m.down(); subprocess.run(['chmod', '-R', 'u+rwX', str(out)]); [shutil.rmtree(out / 'work' / n) for n in ('layer', 'work', 'tmp')]; return row
if __name__ == '__main__':
    out, MODEL, arm, seed = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]); out.mkdir(parents=True, exist_ok=True); TOOLS = list(joined.TOOLS); model = None; new = tb.live.Socrates
    if MODEL == 'lfm3': tb.talk.render = nl_lfm.render; new = nl_lfm.Socrates
    for n in sys.argv[5:]:
        if (out / n).exists(): continue
        try: model = model or new(os.environ['SOCRATES_' + MODEL.upper()]); r = run(out / n, n, seed, model, arm)
        except Exception as e: traceback.print_exc(); model and model.p.kill(); model = None; r = dict(task=n, model=MODEL, seed=seed, arm=arm, end='broken', passed=False, why=repr(e)[:300])
        with open(out / 'rows.jsonl', 'a') as f: f.write(json.dumps(r) + '\n')
