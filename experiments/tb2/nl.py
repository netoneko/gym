"""nl.py OUT SEED TASK..: the short terminal tasks from NL2Bash and InterCode in tb.py's machine (Ubuntu 24.04, python3), with the same tools and prompt. Nobody steps in. 300 s a task, turns are not counted. NL: the tasks after fixtures.sh.
Graded as the older rounds were: by what his last tool call printed and the files he leaves. Beside it: `any`, whether any of his outputs would have passed with the files as they are at the end, and `reply`, the same for his answer.
nl.py --check TASK..: the solution passes; doing nothing does not."""
import base64, json, os, shutil, subprocess, sys, tempfile, time, traceback
from pathlib import Path
import tb
NL, LIMIT = Path(os.environ['NL']), 300
def text(r): return '\n'.join(r.splitlines()[:-1]) if r.splitlines() and r.splitlines()[-1].startswith('Exit status:') else r
def prepare(m, t): c, said = m.sh(f'cd /testbed; echo {base64.b64encode((t / "environment/setup.sh").read_bytes()).decode()} | base64 -d > /tmp/.s; bash /tmp/.s; c=$?; rm /tmp/.s; exit $c'); assert c == 0, said
def score(m, t, out):
    m.ask(dict(put='/logs/agent/stdout', data=base64.b64encode(out.encode()).decode())); m.ask(dict(put='/tests/test.sh', data=base64.b64encode((t / 'tests/test.sh').read_bytes()).decode())); m.sh('mkdir -p /logs/verifier; rm -f /logs/verifier/reward.txt; bash /tests/test.sh', 20); return m.sh('cat /logs/verifier/reward.txt')[1].strip() == '1'
def run(out, name, seed, model):
    t = NL / name; out.mkdir(parents=True); J = tb.Joined(model, out / 'work', tb.Journal(out / 'receipts'), 'nl'); prepare(J.m, t); st = J.start(tb.system(J.m), (t / 'instruction.md').read_text().strip()); t0 = time.monotonic(); J.until = t0 + LIMIT; costs, end = [], ''
    while not end:
        if time.monotonic() >= J.until: end = 'deadline'; break
        try: st = J.turn(st, f'b0:{len(costs) + 1}', seed, deadline=J.until)
        except tb.Full as e: end = f'memory full: {e}'; break
        costs.append(st.cost); end = st.end; print(time.strftime('%T'), name, st.name, round(time.monotonic() - t0), st.cost['prompt'], st.cost['written'], st.end, [(c['name'], not tb.solve.bad(c)) for c in st.did], file=sys.stderr, flush=True)
    s = round(time.monotonic() - t0, 1); O = [text(c['result']) for x in st.line() for c in x.did if c['name'] in ('bash', 'python')]; reply = (st.messages[-1].get('content') or '') if end == 'answered' else ''; last = score(J.m, t, O[-1] if O else ''); row = dict(task=name, seed=seed, end=end, passed=last, any=last or any(score(J.m, t, o) for o in O[:-1]), reply=score(J.m, t, reply), seconds=s, turns=len(costs), written=sum(c['written'] for c in costs), read=sum(c['read'] for c in costs), last=(O[-1] if O else '')[:600], answer=reply[:1500], machine=os.environ.get('MACHINE', '?')); (out / 'row.json').write_text(json.dumps(row, indent=1)); J.m.down(); subprocess.run(['chmod', '-R', 'u+rwX', str(out)]); [shutil.rmtree(out / 'work' / n) for n in ('layer', 'work', 'tmp')]; return row
def check(names):
    bad = 0
    for n in names:
        R = []
        for solve in (False, True):
            with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
                m = tb.Machine('nl', d, tb.agent(Path(d) / 'agent')); prepare(m, NL / n); o = ''
                if solve: m.ask(dict(put='/solve.sh', data=base64.b64encode((NL / n / 'solution/solve.sh').read_bytes()).decode())); o = m.sh('cd /testbed; bash /solve.sh')[1]
                R.append(score(m, NL / n, o)); m.down(); subprocess.run(['chmod', '-R', 'u+rwX', d])
        if R != [False, True]: bad += 1; print('BAD', n, R, flush=True)
    print(len(names), 'checked,', bad, 'bad', flush=True)
if __name__ == '__main__':
    if sys.argv[1] == '--check': check(sys.argv[2:])
    else:
        out, model = Path(sys.argv[1]), None; out.mkdir(parents=True, exist_ok=True)
        for n in sys.argv[3:]:
            if (out / n).exists(): continue
            try: model = model or tb.live.Socrates(os.environ['SOCRATES']); r = run(out / n, n, int(sys.argv[2]), model)
            except Exception as e: traceback.print_exc(); model = None; r = dict(task=n, end='broken', passed=False, why=repr(e)[:300])
            with open(out / 'rows.jsonl', 'a') as f: f.write(json.dumps(r) + '\n')
