"""trace.py rows TRIES.jsonl [N ..]: recorded tries as input for sage-profile, which reads the same tokens again and writes down what the layers hold. Nothing is chosen anew, so listening cannot change a try.
Each row begins one token before the place, as Socrates does, and a tool's answer is read at once, as he does. Recorded: every STRIDE-th token, and the landmarks (first token, close of a thought, a call, last)."""
import json, os, sys
from pathlib import Path
RAW = Path(os.environ['LAB_RAW']); STRIDE = 4; END, START, CLOSE, CALL, THINK, NL = 248046, 248045, 248069, 248058, 248068, 198
def row(t, runs={}):
    r = t['recipe']; T = runs.setdefault(r['case'], json.loads((RAW / f"{r['case']}.json").read_text()))['turns'][r['turn']]; known = T['prompt_ids'] + T['output_ids'][:r['at']]; out = known[-1:] + t['ids']; together = []; i = 1
    while i < len(out):
        if out[i] == END and out[i + 1:i + 3] == [NL, START]:   # an answer from outside: from the last word of the call up to, not with, the last word of the answer
            last = next(j for j in range(i, len(out)) if out[j:j + 2] == [THINK, NL]) + 1; together.append([i - 1, last]); i = last
        i += 1
    marks = {1, len(out) - 1} | {i + 1 for i, w in enumerate(out) if w in (CLOSE, CALL)}; inside = lambda i: any(a < i < b for a, b in together)
    return dict(id=dict(r, end=t['end'], right=t['right']), prompt=known[:-1], output=out, together=together, at=[i for i in range(1, len(out)) if (i in marks or i % STRIDE == 0) and not inside(i)])
if __name__ == '__main__':
    L = [json.loads(x) for x in Path(sys.argv[2]).read_text().splitlines()]; N = list(map(int, sys.argv[3:])) or range(len(L))
    for t in sorted((L[n] for n in N), key=lambda t: json.dumps({k: t['recipe'][k] for k in ('case', 'turn', 'at')})): print(json.dumps(row(t)))
