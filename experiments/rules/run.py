"""run.py OUT MODEL SEED TASK..: each short task twice, one after the other: `plain` as in nl.py, `rules` with rules.txt as four more lines in the prompt's list of how to work. MODEL: bonsai or lfm3. Nobody steps in; words without a tool are the answer. 300 s. The order of the two changes from task to task.
run.py --prompt: the prompt with the rules."""
import json, os, shutil, subprocess, sys, time, traceback
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / 'glmdebug')]
import case   # its manifest: reading a file for the memory is no access
from case import c, tb, joined, nl, nl_lfm
RULES = (H / 'rules.txt').read_text().strip()
def system(text, arm): assert text.count(c.OLD) == 1; return text.replace(c.OLD, RULES + '\n' + c.OLD) if arm == 'rules' else text
def run(out, name, seed, model, which, arm):
    t = nl.NL / name; out.mkdir(parents=True); J = c.Contract(model, out / 'work', tb.Journal(out / 'receipts'), 'nl'); J.ends = (); nl.prepare(J.m, t); st = J.start(system(tb.system(J.m), arm), (t / 'instruction.md').read_text().strip()); model.tokens('ready')
    r = c.go(J, st, seed, nl.LIMIT, False); st = r['state']; D = [x for s in st.line() for x in s.did]; O = [nl.text(x['result']) for x in D if x['name'] in ('bash', 'python')]; grade = nl.score(J.m, t, O[-1] if O else ''); C = r['costs']; files = J.m.sh('cd /testbed; find . -mindepth 1 -printf "%y %m %s %p\\n" | sort -k4 | head -n 40')[1]
    row = dict(task=name, model=which, arm=arm, seed=seed, end=r['end'], passed=grade, any=grade or any(nl.score(J.m, t, o) for o in O[:-1]), reply=nl.score(J.m, t, r['answer']), seconds=r['seconds'], turns=len(C), written=sum(x['written'] for x in C), read=sum(x['read'] for x in C), did=[dict(name=x['name'], args=x['args'], result=x['result'][:900]) for x in D], answer=r['answer'][:1500], files=files, machine=os.environ.get('MACHINE', '?'), receipt=st.head)
    (out / 'row.json').write_text(json.dumps(row, indent=1)); J.m.down(); subprocess.run(['chmod', '-R', 'u+rwX', str(out)]); shutil.rmtree(out / 'work'); return row
if __name__ == '__main__':
    if sys.argv[1] == '--prompt': print(system((H.parent / 'vibe/meow-files-system.txt').read_text(), 'rules')); sys.exit()
    out, which, seed, model = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), None; out.mkdir(parents=True, exist_ok=True); new = tb.live.Socrates
    if which == 'lfm3': tb.talk.render = nl_lfm.render; new = nl_lfm.Socrates
    for i, n in enumerate(sys.argv[4:]):
        for arm in (('plain', 'rules') if i % 2 == 0 else ('rules', 'plain')):
            d = out / f'{n}-{arm}'
            if d.exists(): continue
            try: model = model or new(os.environ['SOCRATES_' + which.upper()]); r = run(d, n, seed, model, which, arm)
            except Exception as e: traceback.print_exc(); model and model.p.kill(); model = None; r = dict(task=n, model=which, arm=arm, seed=seed, end='broken', passed=False, why=repr(e)[:300])
            print(time.strftime('%T'), which, n, arm, r['end'], r['passed'], r.get('seconds'), r.get('turns'), flush=True)
            with open(out / 'rows.jsonl', 'a') as f: f.write(json.dumps(r) + '\n')
