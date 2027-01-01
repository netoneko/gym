"""reread.py OUT N: the prompts of turns N and N+1 of a recorded run, one after the other, in a fresh Socrates: how much of the second is read again. Nothing is written by the model but one word."""
import json, os, subprocess, sys, time
from pathlib import Path
import joined, live, talk
out, n = Path(sys.argv[1]), int(sys.argv[2]); R = [json.loads(l) for l in (out / 'receipts/receipts.jsonl').read_text().splitlines()]; B = lambda h: (out / 'receipts/blobs' / h).read_text(); M = [dict(role='system', content=B(R[0]['system_blob'])), dict(role='user', content=B(R[0]['request_blob']))]; P = []
for r in R[1:]:
    if r['kind'] != 'turn': break
    P.append(talk.render(M, joined.TOOLS)); m = json.loads(B(r['message_blob'])); M.append(m); M += [dict(role='tool', tool_call_id=c['id'], content=d['result']) for c, d in zip(m.get('tool_calls') or [], json.loads(B(r['did_blob'])))]
s = live.Socrates(os.environ['SOCRATES'])
for i in (n, n + 1):
    ids = s.tokens(P[i - 1]); f = f'reread-{i}'; q = json.dumps(dict(schema=1, case=f, intent='icarus', names='bash', split='icarus', seed=1, first=None, grade={}, tools=joined.TOOLS, limits=joined.LIMITS, turns=[dict(prompt_ids=ids, output_ids=[], before=dict(tasks=[], page=[]), events=[])])); subprocess.run(live.shlex.split(s.put.replace('{}', f + '.json')), input=q.encode(), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); t = time.monotonic(); k = 0
    for x in (f'load {f} 0', 'seek 0', 'reset', 'choice 0.7 0.8', 'seed 1', 'run 1'): s.ask(x); k += s.new
    print('turn', i, 'prompt', len(ids), 'read', k, round(time.monotonic() - t, 1), 's', flush=True)
