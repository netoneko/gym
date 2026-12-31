"""why.py OUT: where do the chains go wrong first? Written AFTER the main runs, so it describes and tests nothing. A run `invents` if it writes to its own input file."""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path[:0] = ['../lists', '../task-management', '../atlas']
import look_jobs
J = {j['id']: j for j in look_jobs.build('main')}; T = defaultdict(Counter); K = defaultdict(Counter); by = defaultdict(Counter); show = []
for p in sorted(Path(sys.argv[1]).glob('chain-*.json')):
    r = json.loads(p.read_text()); P = J[r['case']]['parts']; src = re.findall(r'> (\S+)$', P[0]['setup'])[-1]; a = r['arm']
    C = [str(e['args'].get('command', '')) for t in r['turns'] for e in t['events'] if e['name'] == 'bash']
    w = next((i for i, c in enumerate(C) if re.search(rf'(>\s*|tee\s+|-i\s[^|;&]*|\bmv\b[^;&|\n]*\s)["\']?(/testbed/)?{re.escape(src)}\b', c)), None)
    seen = w is not None and any(re.search(rf'\b(cat|head|tail|nl|od|less)\b[^|;&>\n]*{re.escape(src)}|<\s*{re.escape(src)}', c) for c in C[:w])
    g = r['grade']['parts']; bad = next((i for i, x in enumerate(g) if not x), None)
    k = 'whole' if bad is None else 'invents' if w is not None else 'other'
    T[a][k] += 1; T[a]['parts_' + k] += sum(g); by[r['case']][k] += 1
    if w is not None: show.append((r['case'], a, r['seed'], 'read first' if seen else 'unread', f'{sum(g)}/8', C[w][:90].replace('\n', '\\n')))
    if k == 'other': K[P[bad]['kind']][a] += 1
print('chains, by arm (whole; input overwritten; other first mistake) and parts right in each'); [print(' ', a, dict(T[a])) for a in ('plain', 'care', 'look', 'expect')]
print('by job'); [print(' ', c, dict(by[c])) for c in sorted(by)]
print('first wrong part, input left alone'); [print(' ', k, sum(v.values()), dict(v)) for k, v in sorted(K.items(), key=lambda x: -sum(x[1].values()))]
print('runs that wrote to their input'); [print(' ', *s) for s in show]
print('the last command that wrote the first wrong part (swap, twice), and what Bonsai said just before and after, `expect` only')
for p in sorted(Path(sys.argv[1]).glob('chain-*.json')):
    r = json.loads(p.read_text()); P = J[r['case']]['parts']; g = r['grade']['parts']; bad = next((i for i, x in enumerate(g) if not x), None)
    if bad is None or P[bad]['kind'] not in ('swap', 'twice') or r['arm'] != 'expect': continue
    E = [(n, str(e['args'].get('command', ''))) for n, t in enumerate(r['turns']) for e in t['events'] if e['name'] == 'bash']; f = P[bad]['out']; W = [x for x in E if re.search(rf'>\s*["\']?(/testbed/)?{re.escape(f)}\b', x[1])]
    if not W: print(' ', r['case'], r['seed'], P[bad]['kind'], 'never written', r['stop']); continue
    n, c = W[-1]; say = lambda n: ' '.join(((r['turns'][n]['message'].get('reasoning_content') or '') + ' | ' + (r['turns'][n]['message'].get('content') or '')).split()) if n < len(r['turns']) else ''
    print(f"  {r['case']} {r['seed']} {P[bad]['kind']}\n    BEFORE ...{say(n)[-420:]}\n    DID {c[:260]!r}\n    AFTER {say(n + 1)[:200]} // {say(n + 2)[:200]}\n    RIGHT {P[bad]['test'][-90:]!r}")
print('chains: was the RIGHT content of the file (all its numbers, in order) in what Bonsai said before the command that first wrote it? A lower bound: numbered lists are missed')
N = defaultdict(Counter); M = defaultdict(Counter)   # M: only parts whose input was right when they were first written, so a mistake is their own
for p in sorted(Path(sys.argv[1]).glob('chain-*.json')):
    r = json.loads(p.read_text()); E = [(n, e) for n, t in enumerate(r['turns']) for e in t['events'] if e['name'] == 'bash' and e['hold']]
    for i, q in enumerate(J[r['case']]['parts']):
        w = next(((n, e) for n, e in E if re.search(rf'(>\s*|tee\s+|-o\s+|\bmv\b[^;&|\n]*\s)["\']?(/testbed/)?{re.escape(q["out"])}\b', str(e['args'].get('command', '')))), None)
        if w is None: N[r['arm']]['never written'] += 1; continue
        want = ' ' + ' '.join(re.findall(r'\d+', q['test'].split("%s\\n", 1)[1])) + ' '; said = any(want in ' ' + ' '.join(re.findall(r'\d+', (t['message'].get('reasoning_content') or '') + ' ' + (t['message'].get('content') or ''))) + ' ' for t in r['turns'][:w[0] + 1])
        N[r['arm']][('said' if said else 'not said') + (', right at once' if w[1]['hold'][i] else ', wrong at first' + (', mended' if r['grade']['parts'][i] else ', stayed wrong'))] += 1
        if i == 0 or w[1]['hold'][i - 1]: M[r['arm']][('said' if said else 'not said') + (', right at once' if w[1]['hold'][i] else ', wrong at first' + (', mended' if r['grade']['parts'][i] else ', stayed wrong'))] += 1
[print(' ', a, dict(sorted(N[a].items()))) for a in ('plain', 'care', 'look', 'expect')]
print('the same, only parts whose input was right at that moment')
[print(' ', a, dict(sorted(M[a].items()))) for a in ('plain', 'care', 'look', 'expect')]; print('  all', dict(sorted(sum(M.values(), Counter()).items())))
