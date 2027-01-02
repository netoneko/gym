"""pick.py EVIDENCE/semantic-intervention/blind: every run of arm A that was read as wrong. Order drawn with seed 7; what both failed comes first, as a complete first block."""
import json, random, sys
from pathlib import Path
B = Path(sys.argv[1]); K = json.loads((B / 'answers-key.json').read_text()); F = []
for l in (B / 'read-by-hand.txt').read_text().split('\n'):
    if l.strip():
        t, v = l.split()
        for c, x in zip('abcdefghij', v):
            m, w = K[f'{t}/{c}']
            if w == 'A' and x == '0': F.append((m, t))
both = {t for m, t in F if (('bonsai' if m == 'lfm3' else 'lfm3'), t) in F}; F.sort(); random.Random(7).shuffle(F); F.sort(key=lambda x: x[1] not in both); Path('cases').write_text('\n'.join('/'.join(x) for x in F) + '\n'); print(len(F), sum(m == 'lfm3' for m, _ in F), sum(m == 'bonsai' for m, _ in F), len(both), len({t for _, t in F}))
