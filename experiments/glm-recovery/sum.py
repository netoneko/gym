"""sum.py EVIDENCE/glm-recovery EVIDENCE/rules: the tries so far by the old grade, only seeds that have both P and G; and her findings against the labels read by hand."""
import collections, json, sys
from pathlib import Path
E, Q = map(Path, sys.argv[1:3]); K = json.loads((Q / 'key.json').read_text()); L = {}
for l in (Q / 'read-by-hand.txt').read_text().split('\n'):
    if l.strip():
        t, v = l.split()[:2]
        for c, x in zip('abcd', v): m, a = K[f'{t}/{c}'][:2]; L[m, a, t] = x == '1'
lab = lambda k: 'right' if L[k.split('/')[0], 'plain', k.split('/')[1]] else 'wrong'; load = lambda f: [json.loads(l) for l in open(E / f)]; F = load('findings.jsonl'); by = collections.defaultdict(dict); [by[r['case']].__setitem__((r['arm'], r['seed']), r) for r in load('tries.jsonl')]
for m in ('lfm3', 'bonsai'):
    X = [f for f in F if f['case'].startswith(m)]; print(m, 'run x finding', dict(collections.Counter((lab(f['case']), f['verdict']) for f in X)), 'first turn', sorted(collections.Counter(f['turn'] for f in X if f['usable'] and lab(f['case']) == 'wrong').items()), collections.Counter(f['kind'] for f in X if f['usable'] and lab(f['case']) == 'wrong').most_common())
    for kind in ('wrong', 'right'):
     n = collections.Counter(); w = collections.Counter(); never = 0
     for k, v in by.items():
        s = [q for q in (101, 102, 103) if ('P', q) in v and ('G', q) in v]
        if not k.startswith(m) or not s or lab(k) != kind: continue
        g = {a: sum(v[a, q]['grade'] for q in s) for a in 'PG'}; n['P'] += g['P']; n['G'] += g['G']; n['tries an arm'] += len(s); w['G better' if g['G'] > g['P'] else 'P better' if g['P'] > g['G'] else 'same'] += 1; never += not g['P'] + g['G']
     print('  tries on runs that were', kind, 'cases', sum(w.values()), dict(n), dict(w), 'never right', never)
