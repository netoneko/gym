"""sum.py RUN: a table of every finished case of both supervisors. Grades are automatic; supervisors never saw them."""
import json, sys
from pathlib import Path
O = Path(sys.argv[1]); L = lambda f: [json.loads(l) for l in open(f)] if f.exists() else []; C = json.loads((Path(__file__).parent / 'cases.json').read_text())
print('| Case | Worker, task | Who | Says | Starts at turn | Tries: way, hint, output right, answer right | Looks | Questions | Own s | Waited s |\n|---|---|---|---|---:|---|---:|---:|---:|---:|')
for n in sorted(x for x in C if x.startswith('case')):
    for w in ('glm', 'sol'):
        d = O / w / n
        if not (d / 'record.json').exists(): continue
        r = json.loads((d / 'record.json').read_text()); G = {g['n']: g for g in L(d / 'graded.jsonl')}; y = {True: 'yes', False: 'no', None: '-', 1: 'yes', 0: 'no'}; u = r['used']
        print('|', n, '|', C[n]['model'], C[n]['task'], '|', w, '|', r.get('state'), '|', r.get('origin_turn'), '|', '; '.join(f"{t['mode']}, {t['hint_class']}, {y[G[t['n']]['grade']]}, {y[G[t['n']]['answer_grade']]}" for t in L(d / 'tries.jsonl')) or 'none', '|', u['look'], '|', u['ask_worker'], '|', round(r['thinking']), '|', round(r['waited']), '|')
