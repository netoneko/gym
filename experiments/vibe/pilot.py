"""pilot.py OUT MODEL SEED [TASK..]: every task in both harnesses (HARNESSES), the one that goes first alternating; a run that is there is not run again. Before each run the server is given another prompt, so that no run finds its own beginning in the cache."""
import json, os, subprocess, sys, urllib.request
from pathlib import Path
import grade, look
H = Path(__file__).resolve().parent; C = H.parent / 'errands/collect'; out, model, seed = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]); HS = os.environ.get('HARNESSES', 'vibe meow').split(); TASKS = sys.argv[4:] or ['preferences', 'inventory', 'elapsed', 'meeting', 'dispatch', 'reservations']
def post(body): return json.load(urllib.request.urlopen(urllib.request.Request(os.environ['SERVER'] + '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=120))
for i, t in enumerate(TASKS):
    for h in HS[::1 if (i + seed) % 2 else -1]:
        d = out / f'{model}-{h}-{t}-{seed}'
        if (d / 'graded.json').exists(): continue
        if d.exists(): sys.exit(f'{d} was begun and not finished: look first')
        post(dict(messages=[dict(role='user', content='Say ok.')], max_tokens=1)); f = C / f'{t}.files'
        subprocess.run([H / 'run.sh', h, model, C / f'{t}.txt', f if f.is_dir() else '-', d, str(seed)], check=True, stdout=subprocess.DEVNULL); r = json.loads((d / 'row.json').read_text()); g, why = grade.grade(t, d); m = look.measure(d)
        e = d / 'log/vibe/export.json'; stop = json.loads(e.read_text()).get('outcome') if e.exists() else None; r.update(task=t, grade=g, why=why, outcome=stop, **m); (d / 'graded.json').write_text(json.dumps(r)); print(model, h, t, seed, g, f"{r['seconds']:.0f} s, requests {m['requests']}, calls {m['calls']}, repeated {m['repeated']}, peak {m['peak']}, first prompt {m['first_prompt']}, status {r['status']} {stop or ''}", '|', '; '.join(why)[:160], flush=True)
print('over')
