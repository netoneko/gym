"""pick.py EVIDENCE/rules: the cases, from the labels alone. The first block: 8 tasks both failed, 4 more failures of each model, 4 right ones of each. Then the rest. Drawn with seed 7, before any of these runs was opened for this."""
import json, random, sys
from pathlib import Path
E = Path(sys.argv[1]); K = json.loads((E / 'key.json').read_text()); L = {}
for l in (E / 'read-by-hand.txt').read_text().split('\n'):
    if l.strip():
        t, v = l.split()[:2]
        for s, x in zip('abcd', v): m, arm = K[f'{t}/{s}'][:2]; L[m, arm, t] = x == '1'
bad = {m: sorted(t for (n, a, t), x in L.items() if n == m and a == 'plain' and not x) for m in ('lfm3', 'bonsai')}; good = {m: sorted(t for (n, a, t), x in L.items() if n == m and a == 'plain' and x) for m in bad}
r = random.Random(7); both = sorted(set(bad['lfm3']) & set(bad['bonsai'])); r.shuffle(both); one = {m: [t for t in bad[m] if t not in both] for m in bad}; [r.shuffle(one[m]) for m in one]; C = {m: r.sample(good[m], 8) for m in good}
first = [f'{m}/{t}' for t in both[:8] for m in bad] + [f'{m}/{t}' for m in bad for t in one[m][:4] + C[m][:4]]; rest = [f'{m}/{t}' for t in both[8:] for m in bad] + [f'{m}/{t}' for m in bad for t in one[m][4:] + C[m][4:]]; r.shuffle(first); r.shuffle(rest)
Path('block-1').write_text(' '.join(first) + '\n'); Path('block-2').write_text(' '.join(rest) + '\n'); Path('controls').write_text(' '.join(f'{m}/{t}' for m in C for t in C[m]) + '\n'); print(len(first), len(rest), {m: len(b) for m, b in bad.items()}, len(both))
