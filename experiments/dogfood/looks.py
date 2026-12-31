"""looks.py TRIES.jsonl..: right tries by whether Bonsai ran a command that wrote nothing before the one that wrote. Made after the outcomes were known."""
import json, sys, collections as C
D = C.defaultdict(lambda: C.defaultdict(lambda: [0, 0])); P = C.defaultdict(lambda: C.defaultdict(list))
for f in sys.argv[1:]:
    for t in map(json.loads, open(f)):
        if t['end'] != 'wrote': continue
        r = t['recipe']; k = 'looked' if len(t['turns']) > 1 else 'wrote at once'; d = D[r['case']][k]; d[0] += t['right']; d[1] += 1; P[r['case'], r['turn'], r['at'], r['machine']][k].append(t['right'])
print(f"{'':20s}{'looked first':>16s}{'wrote at once':>16s}")
for c, d in D.items(): print(f'{c:20s}' + ''.join(f"{d[k][0]} of {d[k][1]}".rjust(16) for k in ('looked', 'wrote at once')))
s = lambda k: (sum(d[k][0] for d in D.values()), sum(d[k][1] for d in D.values())); print(f"{'all':20s}" + ''.join('{} of {}'.format(*s(k)).rjust(16) for k in ('looked', 'wrote at once')))
J = C.defaultdict(list)
for (c, *_), x in P.items():
    if x['looked'] and x['wrote at once']: J[c].append(sum(x['looked']) / len(x['looked']) - sum(x['wrote at once']) / len(x['wrote at once']))
print('same place, looked minus at once, points: ' + ', '.join(f'{c[:8].strip("-")} {100 * sum(v) / len(v):+.0f} ({len(v)} places)' for c, v in J.items())); print(f'mean of the {len(J)} runs {100 * sum(sum(v) / len(v) for v in J.values()) / len(J):+.0f}')
