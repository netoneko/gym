"""sheet.py TRIES RUNS TASKS OUT: every try, to be read by hand. Worker, note, seed and grade hidden, order drawn with seed 93. `kept`: the recorded calls before the point where the try begins."""
import json, random, sys
from pathlib import Path
tries, runs, tasks, out = map(Path, sys.argv[1:5]); out.mkdir(parents=True, exist_ok=True); rng = random.Random(93); by, key, S = {}, {}, []
cut = lambda s, n: s if len(s := str(s).strip()) <= n else s[:n * 2 // 3] + ' [...] ' + s[-n // 3:]
def kept(r):
    p = runs / r['model'] / f"{r['task']}-plain/receipts"; B = lambda h: json.loads((p / 'blobs' / h).read_text()); return [x for q in [q for q in map(json.loads, open(p / 'receipts.jsonl')) if q['kind'] == 'turn'][:r['before']] for x in B(q['did_blob'])]
def call(x, w='$'): a = x.get('args'); a = a.get('command') or a.get('code') or json.dumps(a) if isinstance(a, dict) else a; return f'  {w} ' + cut(a, 330) + '\n  > ' + cut(x['result'], 300).replace('\n', ' | ')
for l in open(tries): r = json.loads(l); by.setdefault(r['task'], []).append(r)
names = sorted(by); rng.shuffle(names)
for n in names:
    v = by[n]; rng.shuffle(v); S.append(f'\n##### {n}: ' + (tasks / n / 'instruction.md').read_text().strip()); [S.append('GOLD ' + cut(' ; '.join(l for l in p.read_text().splitlines() if l and not l.startswith('#')), 400)) for p in (tasks / n / 'solution').glob('*')]
    for i, r in enumerate(v):
        c = 'abcdefghijklmnop'[i]; key[f'{n}/{c}'] = (r['model'], r['arm'], r['seed']); S.append(f"--{c} end={r['end']}"); S += [call(x, 'kept') for x in kept(r)[-2:]]; D = r['did']
        for x in (D if len(D) <= 4 else D[:1] + [None] + D[-3:]): S.append(call(x) if x else f'   .. {len(D) - 4} more')
        S.append('  = ' + cut(r['answer'], 450).replace('\n', ' | ')); r['changed'] and S.append('  CHANGED ' + cut('; '.join(map(str, r['changed'])), 300))
(out / 'key.json').write_text(json.dumps(key)); (out / 'sheet.txt').write_text('\n'.join(S)); print(len(names), len(key), len('\n'.join(S)))
