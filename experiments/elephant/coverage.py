"""coverage.py OUT: which lines of the story Bonsai was shown, turn by turn, in the line that led to the end; how often again; how much of them was still before him when he wrote report.md."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; story = (H / 'tower-of-the-elephant.txt').read_text().splitlines(); at = {}
for i, l in enumerate(story, 1):
    if len(l) > 25: at.setdefault(l, i)
out = Path(sys.argv[1]); R = {r['hash']: r for r in map(json.loads, (out / 'receipts/receipts.jsonl').read_text().splitlines())}; B = lambda h: json.loads((out / 'receipts/blobs' / h).read_text())
def spans(L):
    L = sorted(L); S = []
    for x in L:
        if S and x - S[-1][1] <= 3: S[-1][1] = x
        else: S.append([x, x])
    return ', '.join(f'{a}-{b}' for a, b in S)
h = json.loads((out / 'row.json').read_text())['receipt'] if (out / 'row.json').exists() else list(R)[-1]; line = []
while h: line.append(R[h]); h = R[h]['parent']
seen, again = set(), 0
for r in reversed(line):
    if r['kind'] in ('compaction', 'rewind'): print(r['kind'], {k: r[k] for k in ('journal_tokens', 'tokens', 'gone', 'kept', 'strategy', 'failure', 'at') if k in r})
    if r['kind'] != 'turn': continue
    for c in B(r['did_blob']):
        now = {at[l] for l in c['result'].splitlines() if l in at}; again += len(now & seen); print(r['state'], c['name'], str({k: v if len(str(v)) < 90 else str(v)[:90] + '…' for k, v in c['args'].items()})[:150], '->', spans(now) or '-', f'({len(now - seen)} new)' if now else c['result'][-60:].replace('\n', ' / ')); seen |= now
print(f'shown {len(seen)} of {len(at)} lines with text, {again} again; never shown: {spans(set(at.values()) - seen) or "none"}')
