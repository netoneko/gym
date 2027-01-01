"""check.py OUT LOAD FAMILY STATE: before any run: the task comes out twice alike from its saved state and its prompt fits our template; the untouched task is judged wrong."""
import hashlib, json, os, sys
from pathlib import Path
import run
out = Path(sys.argv[1]).resolve(); R = []
os.environ['SAVE'] = '1'
for k in '123':
    if k == '2': del os.environ['SAVE']
    o = out / k; (o / 'box').mkdir(parents=True); b = run.Box(o, *sys.argv[2:5]); g = b.ask(None, 240); assert g and 'failed' not in g, g; run.prompt(g); F = {str(p.relative_to(o / 'box/t')): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((o / 'box/t').rglob('*')) if p.is_file()}; R.append((g['prompt'], g['tools'], F)); v = b.ask(dict(judge=True), 120); b.close()
_, A, B = R; print(json.dumps(dict(task=sys.argv[2:5], same_request=A[:2] == B[:2], files=len(A[2]), other=sorted(k for k in A[2] | B[2] if A[2].get(k) != B[2].get(k))[:12], untouched=v)))
