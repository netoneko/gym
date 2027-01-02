"""sheet.py first|answers RUNS TASKS OUT: what is read by hand. No model, no arm, no verdict, no grade. Order drawn with seed 91 / 92.
first: for every task the first proposal of both models (a, b). answers: every run that was really made, once."""
import json, random, sys
from pathlib import Path
what, runs, tasks, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]); out.mkdir(parents=True, exist_ok=True)
rng = random.Random(91 if what == 'first' else 92); by = {}; key = {}; sheet = []
def cut(s, n): s = str(s).strip(); return s if len(s) <= n else s[:n * 2 // 3] + ' [...] ' + s[-n // 3:]
for d in sorted(runs.glob('*-[123]')):
    for l in open(d / 'runs.jsonl'):
        r = json.loads(l)
        if what == 'answers' or r['way'] == 'A':
            r['dir'] = d; by.setdefault(r['task'], []).append(r)
names = sorted(by); rng.shuffle(names)
for n in names:
    v = by[n]; rng.shuffle(v); sheet.append(f'\n##### {n}: ' + (tasks / n / 'instruction.md').read_text().strip())
    for p in (tasks / n / 'solution').glob('*'): sheet.append('GOLD ' + cut(' ; '.join(l for l in p.read_text().splitlines() if l and not l.startswith('#')), 400))
    for i, r in enumerate(v):
        c = 'abcdefghij'[i]; key[f'{n}/{c}'] = (r['model'], r['way'])
        if what == 'first':
            g = r['dir'] / n / 'A/review-first/glm.json'; t = 'no call'
            if g.exists():
                asked = json.loads(g.read_text())['asked'][1]['content']; t = asked.split('WHAT IT WANTS TO RUN, in this order\n')[1]
            sheet.append(f'--{c} ' + cut(t, 1500)); continue
        sheet.append(f'--{c} end={r["end"]}'); D = r['did']
        for x in (D if len(D) <= 4 else D[:1] + [None] + D[-3:]):
            if x is None: sheet.append(f'   .. {len(D) - 4} more'); continue
            a = x['args']; a = a.get('command') or a.get('code') or json.dumps(a) if isinstance(a, dict) else a; sheet.append('  $ ' + cut(a, 330) + '\n  > ' + cut(x['result'], 330).replace('\n', ' | '))
        sheet.append('  = ' + cut(r['answer'], 480).replace('\n', ' | '))
        if r['changed']: sheet.append('  CHANGED ' + cut('; '.join(map(str, r['changed'])), 300))
(out / f'{what}-key.json').write_text(json.dumps(key)); (out / f'{what}-sheet.txt').write_text('\n'.join(sheet)); print(len(names), 'tasks', len(key), 'entries', len('\n'.join(sheet)), 'characters')
