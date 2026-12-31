"""hunt_read.py OUT: what came of the hunts, described (docs/plan-dogfood.md)."""
import json, sys
from collections import defaultdict
from pathlib import Path
R = [json.loads(p.read_text()) for p in sorted(Path(sys.argv[1]).glob('*.json'))]; ARMS = ('unguided', 'glm', 'glm-edit')
print('case                 class    arm       end       tries  words     s  GLM msgs   wrote     s  right place (turns, words before the end of the window)')
for r in R:
    w = r['tries'][-1] if r['right'] else None; print(f"{r['case']['name']:20} {r['case']['kind']:8} {r['arm']:9} {r['end']:9} {r.get('started', len(r['tries'])):5} {r['words']:6} {r['seconds']:5.0f} {r['glm']['calls']:9} {r['glm']['wrote']:7} {r['glm']['seconds']:5.0f}  " + (f"turn {w['turn']}+{w['at']} ({r['case']['last'] - w['turn']} back)" + (f" forced {[f['text'] for f in w['forced']]}" if w.get('forced') else '') + (f" {[e['line'] for e in w['edits']]}; unchanged was {'right' if w['unchanged'].get('right') else 'wrong'}" if w['edits'] else '') if w else ''))
print('\narm: cases right, tries, tries right, Bonsai words, seconds, GLM words read and written')
for a in ARMS:
    A = [r for r in R if r['arm'] == a]
    if A: print(f"  {a:9} {sum(r['right'] for r in A)} of {len(A)}  tries {sum(r.get('started', len(r['tries'])) for r in A)}  right {sum(t['right'] for r in A for t in r['tries'])}  words {sum(r['words'] for r in A)}  s {sum(r['seconds'] for r in A):.0f}  GLM {sum(r['glm']['read'] for r in A)} and {sum(r['glm']['wrote'] for r in A)}")
E_ = [t for r in R for t in r['tries'] if t.get('edits')]; T = defaultdict(int)
for t in E_: T['+'.join(sorted({e['what'] for e in t['edits']})), 'right' if t['right'] else 'wrong', 'unchanged right' if t['unchanged'].get('right') else 'unchanged wrong'] += 1
print('\nchanged tries, against the same place and seed unchanged:', dict(T)); C = defaultdict(lambda: [0, 0., 0])
for r in R:
    for d in r['journal']:
        if 'command' in d: c = C[d['command'].split()[0]]; c[0] += 1; c[1] += d['wall']; c[2] += 'refused' in d
print('commands to Socrates: times, seconds, refused'); [print(f'  {k:9} {n:4} {s:7.1f} {x}') for k, (n, s, x) in sorted(C.items(), key=lambda x: -x[1][1])]
