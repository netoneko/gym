"""table.py ROWS..: the matrix as Markdown: strategies, then failures. Only failures on which every strategy had its try."""
import json, sys, collections as C
S = dict(R0='start over', R1='into the thought', R2='before the part', RF='same turn, stock', R3='same turn, cold', R4='same turn, wide', R5='same turn, guard', R6='same turn, what failed', R7='same turn, python script')
L = [json.loads(l) for f in sys.argv[1:] for l in open(f)]; full = {tuple(r['key'][:2]) for r in L if r['key'][2] == 'R7'}; first = {tuple(r['key'][:2]): r for r in L if r['key'][2] == 'first'}; D = {tuple(r['key']): r for r in L}
first = {k: r for k, r in first.items() if r['final'] or k in full}; kinds = [k for k, _ in C.Counter(first[k]['failure']['kind'] for k in full).most_common()]
print(f"{len(first)} first runs: {sum(r['final'] for r in first.values())} wholly right, {len(full)} failures.\n\n| Strategy | Past it | Mean cost | For 1,000 of cost | " + ' | '.join(k.capitalize() for k in kinds) + ' |\n|---|' + '---:|' * (3 + len(kinds))); T = []
for s in S:
    m = [D[*k, s] for k in full if D[*k, s].get('eligible')]; n, c = sum(r['helped'] for r in m), sum(r['cost'] for r in m)
    if m: T.append((-n / c, f'| {s} {S[s]} | {n} of {len(m)} | {c / len(m):.0f} | {1000 * n / c:.2f} | ' + ' | '.join(f'{sum(r["helped"] for r in q)} of {len(q)}' if (q := [r for r in m if r['kind'] == k]) else '-' for k in kinds) + ' |'))
print('\n'.join(t for _, t in sorted(T))); rows = [(k, [s for s in S if D[*k, s].get('helped')]) for k in sorted(full)]
print(f"\nAt least one strategy worked on {sum(bool(w) for _, w in rows)} of {len(rows)}.\n\n| Job | Seed | Machine | Kind | Strategies that got past it |\n|---|---:|---|---|---|"); [print(f"| `{j}` | {s} | {first[j, s]['machine']} | {first[j, s]['failure']['kind']} | {', '.join(w) or '**none**'} |") for (j, s), w in rows]
