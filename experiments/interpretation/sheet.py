"""sheet.py RUN TASKS OUT: what is read by hand. readings: every different reading of a request, once, without who wrote it or what was said of it. runs: every run that was made, without worker, arm and grade. Orders drawn with seeds 94 and 95."""
import json, random, sys
from pathlib import Path
run, tasks, out = map(Path, sys.argv[1:4]); out.mkdir(parents=True, exist_ok=True); cut = lambda s, n: s if len(s := str(s).strip()) <= n else s[:n * 2 // 3] + ' [...] ' + s[-n // 3:]
L = lambda f: [json.loads(l) for l in open(run / f)]; gold = lambda n: [f"GOLD {cut(' ; '.join(l for l in p.read_text().splitlines() if l and not l.startswith('#')), 400)}" for p in (tasks / n / 'solution').glob('*')]; head = lambda n: [f'\n##### {n}: ' + (tasks / n / 'instruction.md').read_text().strip()] + gold(n)
rng = random.Random(94); by, key, S = {}, {}, []
for f in sorted((run / 'readings').glob('*/*.json')):
    r = json.loads(f.read_text()); T = [r['reading']] if 'reading' in r else r.get('more', []); [by.setdefault(r['task'], {}).setdefault(t, []).append((r['worker'], r['what'], i)) for i, t in enumerate(T) if t]
names = sorted(by); rng.shuffle(names)
for n in names:
    v = list(by[n]); rng.shuffle(v); S += head(n)
    for i, t in enumerate(v): c = f'{i + 1}'; key[f'{n}/{c}'] = dict(text=t, where=by[n][t]); S.append(f'--{c} {t}')
(out / 'readings-key.json').write_text(json.dumps(key)); (out / 'readings-sheet.txt').write_text('\n'.join(S)); print(len(names), len(key), len('\n'.join(S)))
rng = random.Random(95); by, key, S = {}, {}, []; [by.setdefault(r['task'], []).append(r) for r in L('runs.jsonl')]; names = sorted(by); rng.shuffle(names)
for n in names:
    v = by[n]; rng.shuffle(v); S += head(n)
    for i, r in enumerate(v):
        c = 'abcdefghijklmnop'[i]; key[f'{n}/{c}'] = (r['model'], r['way']); S.append(f"--{c} end={r['end']}"); D = r['did']
        for x in (D if len(D) <= 4 else D[:1] + [None] + D[-3:]):
            if x is None: S.append(f'   .. {len(D) - 4} more'); continue
            a = x['args']; a = a.get('command') or a.get('code') or json.dumps(a) if isinstance(a, dict) else a; S.append('  $ ' + cut(a, 330) + '\n  > ' + cut(x['result'], 330).replace('\n', ' | '))
        S.append('  = ' + cut(r['answer'], 480).replace('\n', ' | ')); r['changed'] and S.append('  CHANGED ' + cut('; '.join(map(str, r['changed'])), 300))
(out / 'runs-key.json').write_text(json.dumps(key)); (out / 'runs-sheet.txt').write_text('\n'.join(S)); print(len(names), len(key), len('\n'.join(S)))
