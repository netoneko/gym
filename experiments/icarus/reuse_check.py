"""reuse_check.py RUN OUT: a recorded run again, turn by turn, with the same seeds: are his words and the tools' answers the same, and is anything read twice? Then, in the same process, back to earlier places and forward again. Exit 0 if everything is the same and nothing was read twice on the way forward. Going back may read something again, since not every state can be kept: it is written down."""
import json, os, subprocess, sys, time
from pathlib import Path
import joined, solve
run, out = Path(sys.argv[1]), Path(sys.argv[2]); R = [json.loads(l) for l in (run / 'receipts/receipts.jsonl').read_text().splitlines()]; B = lambda h: (run / 'receipts/blobs' / h).read_text(); free = lambda: subprocess.run(os.environ['FREE'], shell=True, capture_output=True, text=True).stdout.split() if os.environ.get('FREE') else None
J, st, _ = solve.begin(out, json.loads((run / 'row.json').read_text())['task']); S, rows, bad = [st], [], []; say = lambda what, s, same: (rows.append(dict(what=what, turn=s.name, same=same, free=free(), **{k: s.cost[k] for k in ('prompt', 'read', 'written', 'before', 'write', 'packed', 'reading')})), print(json.dumps(rows[-1]), flush=True), None if same and not (what == 'again' and s.cost['reading']['again']) else bad.append([what, s.name]))
words = lambda s: next(m for m in reversed(s.messages) if m['role'] == 'assistant')
same = lambda a, b: all(words(a).get(k) == words(b).get(k) for k in ('content', 'reasoning_content')) and [(c['name'], c['args'], c['result']) for c in a.did] == [(c['name'], c['args'], c['result']) for c in b.did]   # not the numbers of the calls: they hold the branch's name
for r in (r for r in R if r['kind'] == 'turn'):
    c = r['cost']; s = J.turn(S[-1], r['state'], c['seed'], c['choice']); S.append(s); old = json.loads(B(r['message_blob'])); say('again', s, all(old.get(k) == words(s).get(k) for k in ('content', 'reasoning_content')) and [d['result'] for d in json.loads(B(r['did_blob']))] == [d['result'] for d in s.did])
    if not rows[-1]['same']: print('differs from the record at', s.name, '; the rest goes on from here', flush=True)
n = len(S) - 1
for k in (n // 2, n // 3, n - 1): s = J.turn(S[k], f'back{k}:1', S[k + 1].cost['seed'], S[k + 1].cost['choice']); say(f'back to {S[k].name}', s, same(s, S[k + 1]))
s = J.turn(S[n // 2], 'other:1', 77); say('other seed', s, True); s = J.turn(s, 'other:2', 77) if not s.end else s; say('and on', s, True)
T = solve.sums([dict(prompt=x['prompt'], read=x['read'], written=x['written'], before=x['before'], write=x['write'], tools=0, packed=x['packed'], reading=x['reading']) for x in rows]); (out / 'row.json').write_text(json.dumps(dict(bad=bad, sums=T, rows=rows), indent=1)); print('BAD' if bad else 'OK', bad, json.dumps(T['states'])); sys.exit(bool(bad))
