"""words.py ask TRACE AT OUT N SEED | words.py show OUT: what a single word of ours at one place of a thought leads to. Ask lines go to `rewind`.

Exploratory, on old jobs. The words were fixed before the first try. Those that follow a full stop, and in PLAIN three that carry no sense of going on."""
import json, sys
from collections import Counter, defaultdict
from fork import kind, wilson
AFTER = [' Also,', ' Now,', ' Therefore,', ' Then,', ' Next,', ' First,', ' But', ' So', ' Wait,', ' Hmm,', ' However,', ' Finally,']
PLAIN = [' Blue', ' Table', ' Seven']

if __name__ == '__main__':
    if sys.argv[1] == 'ask':
        t = json.load(open(sys.argv[2])); at, n, s = int(sys.argv[3]), int(sys.argv[5]), int(sys.argv[6]); end = t['output'].index(248069); at = at if at >= 0 else end
        print(json.dumps(dict(id=t['id'], prompt=t['prompt'], output=t['output'], at=[at], seeds=[s, s + n], put=['', *AFTER, *PLAIN])))
    else:
        T = defaultdict(list); [T[r['id'], r['at'], r['put']].append(r) for r in map(json.loads, open(sys.argv[2]))]; last = None
        for (i, at, w), R in sorted(T.items(), key=lambda x: (x[0][:2], -sum(kind(r) != 'never' for r in x[1]))):
            if (i, at) != last: last = i, at; print(f'\n{i}, word {at}')
            c = Counter(kind(r) for r in R); k, n = c['first'] + c['later'], len(R); a, b = wilson(k, n); more = sorted(len(r['text'].split('</think>')[0].split()) for r in R)[n // 2]
            print(f"  {w or '(nothing)':12} list {k:2}/{n} ({100 * a:2.0f}-{100 * b:3.0f}%)  at once {c['first']:2}  goes on for {more:3} words  first tool {dict(Counter(r['first'] for r in R))}")
