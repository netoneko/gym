"""fake.py FOLDER SCRIPT: answers run.py as Socrates would, with the calls in SCRIPT, a list of turns; to test the loop without a model."""
import json, sys
T = json.load(open(sys.argv[2])); n = 0; W = [0] * 10
for l in sys.stdin:
    c, _, x = l.strip().partition(' '); r = {}
    if c == 'tokens': r = dict(tokens=list(range(len(json.loads(x)) // 4)))
    if c == 'run': W = W + [0] * 50; C = T[n]; n += 1; r = dict(stopped='action' if C else 'answer', words=W, written=json.dumps(C), call_in_thought=False, action='call', calls=[dict(op=o, args=a, receipt=None) for o, a in C])
    if c == 'answer': W = W + [0] * (len(x) // 4); r = dict(words=W)
    print(json.dumps(dict(result=r, spent=dict(words=0))), flush=True)
