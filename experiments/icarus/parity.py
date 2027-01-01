"""parity.py RUNS..: is a prompt made here the one that the server got? Each recorded request is made again and its length compared with the server's own count; then each run's calls are run again and the answers and files compared. Nothing is asked of the model."""
import json, os, sys, tempfile
from pathlib import Path
import joined, live, talk
from receipts import Journal
s = live.Socrates(os.environ['SOCRATES']); bad = n = 0; E = joined.H.parent / 'errands/collect'
for r in map(Path, sys.argv[1:]):
    R = [json.loads(l) for l in open(r / 'requests.jsonl')]
    for q in R:
        u = (q['answer'] if isinstance(q['answer'], dict) else json.loads(q['answer'])).get('usage')
        if not u: continue
        assert q['asked']['tools'] == joined.TOOLS; k = len(s.tokens(talk.render(q['asked']['messages'], joined.TOOLS))); n += 1
        if k != u['prompt_tokens']: bad += 1; print('LENGTH', r.name, q['n'], k, u['prompt_tokens'])
    task = r.name.split('-')[1]; F = E / f'{task}.files'
    with tempfile.TemporaryDirectory() as t:
        J = joined.Joined(s, t, Journal(Path(t) / 'j')); S, D = joined.recorded(J, r, F if F.exists() else None, len(R) - 1); a, b = ({p.name: p.read_bytes() for p in d.iterdir() if p.is_file()} for d in (S[-1].dir / 'box', r / 'box')); print(r.name, len(R), 'requests,', len(S) - 1, 'turns run again,', len(D), 'answers differ, files', 'same' if a == b else f'differ: {sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))}')
        for x in D: print('   ', repr(x[0][:200]), '\n    ', repr(x[1][:200]))
print(n, 'prompts,', bad, 'of another length')
