"""Compares replays. python3 read.py OUT [JOURNALS]"""
import json, math, pathlib, random, sys
def plain(v):
    if isinstance(v, dict): return {k: plain(x) for k, x in v.items() if k not in ('seconds', 'listing', 'path')}
    return [plain(x) for x in v] if isinstance(v, list) else v
D = {}
for f in sorted(pathlib.Path(sys.argv[1]).glob('*.jsonl')):
    rows = [json.loads(l) for l in open(f)]; D.setdefault(rows[-1]['journal'], {})[rows[-1]['way']] = ([r for r in rows if 'command' in r], rows[-1])
took = lambda rows, *c: sum(r['took'] for r in rows if not c or r['command'].split()[0] in c)
ways = [w for w in ('off2', 'exact', 'aligned') if any(w in d for d in D.values())]
print('Same as with nothing kept: results, and the whole state at the point and on the branch')
for w in ways:
    pairs = [(x, y) for d in D.values() if w in d and 'off' in d for x, y in zip(d['off'][0], d[w][0], strict=True)]
    bad = [(x['command'], y['command']) for x, y in pairs if plain(x.get('result')) != plain(y.get('result')) or x.get('refused') != y.get('refused') or x['digest'] != y['digest']]
    print(f'  {w:8} {len(pairs) - len(bad)} of {len(pairs)} rows', bad[:5] or '')
if len(sys.argv) > 2:
    n = same = 0
    for name, d in D.items():
        old = [json.loads(l) for l in open(f'{sys.argv[2]}/{name}.jsonl')]
        for x, y in zip(old, d['off'][0], strict=True): n += 1; same += plain(x.get('result')) == plain(y.get('result')) and x.get('refused') == y.get('refused')
    print(f'  the hunt itself, with the program of that day: {same} of {n} rows')
print('\nSeconds in Socrates, a journal each'); print(f"  {'':32}{'off':>8}" + ''.join(f'{w:>9}' for w in ways))
for n, d in D.items(): print(f'  {n:32}' + ''.join(f"{took(d[w][0]):9.1f}" if w in d else '         ' for w in ['off'] + ways))
random.seed(1)
for w in ways:
    P = [(took(d['off'][0]), took(d[w][0])) for d in D.values() if w in d and 'off' in d]
    if not P: continue
    all_ = lambda P: 100 * (sum(b for _, b in P) / sum(a for a, _ in P) - 1)
    mean = lambda P: 100 * (math.exp(sum(math.log(b / a) for a, b in P) / len(P)) - 1)
    boot = sorted(mean(random.choices(P, k=len(P))) for _ in range(5000))
    print(f'\n{w} / off, {len(P)} journals: total {all_(P):+.1f}%; mean of journals {mean(P):+.1f}% [{boot[125]:+.1f}, {boot[4875]:+.1f}]; faster in {sum(b < a for a, b in P)}')
print('\nTotals      load     seek      run    other   words read  exact partly evicted  reading saving restoring  kept MB most  state MB most  RSS MB most  GPU MB most')
for w in ['off'] + ways:
    R = [d[w] for d in D.values() if w in d]; T = lambda k: sum(r[0][-1]['spent'][k] for r in R)
    rows = [x for r in R for x in r[0]]; known = took(rows, 'load', 'seek', 'run')
    print(f"  {w:8}{took(rows, 'load'):7.1f}{took(rows, 'seek'):9.1f}{took(rows, 'run'):9.1f}{took(rows) - known:9.1f}{T('words'):12}{T('exact'):7}{T('partly'):7}{T('evicted'):8}{T('reading'):9.1f}{T('saving'):7.1f}{T('restoring'):10.1f}"
          f"{max(r[0][-1]['spent']['most'] for r in R) / 2**20:14.0f}{max(x['spent']['last'] for x in rows) / 2**20:15.0f}{max(r[1]['rss_kb'] for r in R) / 1024:13.0f}{max(r[1]['gpu_peak'] - r[1]['gpu_before'] for r in R) / 2**20:13.0f}")
