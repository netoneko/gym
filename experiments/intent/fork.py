"""fork.py find TRACE OUT -- REWIND MODEL ... | fork.py show OUT: the word at which a thought was lost or won for the task list.

TRACE: a JSON file {"id", "prompt", "output"} of one recorded turn. `rewind` goes back to a word and lets the model go on with new random choices.
Each try is one of three: `first` (its first tool is a task tool), `later` (it goes to something else but speaks of a list), `never`.
The rate is first + later. Words already written before the point do not count, so a list that was promised before it is not credited to a try.
find: 16 tries at the start, then the stretch with the largest change is halved until it is one word (at most --points places). Then 48 tries with
seeds that were not used before on each side of that word: only these count as proof, since the place was chosen for its difference."""
import argparse, json, math, re, subprocess, sys
from collections import Counter, defaultdict
TALK = re.compile(r"check ?-?list|task (list|tool)s?\b|\btask_(add|update|list|done)|\b(creat|add|track|record|set)\w* (up )?(\w+ ){0,3}tasks?\b", re.I)
CLOSE = 248069

def kind(r): return 'first' if r['first'].startswith('task_') else 'later' if TALK.search(r['text'].split('</think>')[0]) else 'never'
def wilson(k, n, z=1.96):
    p = k / n; m = (p + z * z / 2 / n) / (1 + z * z / n); h = z * (p * (1 - p) / n + z * z / 4 / n / n) ** .5 / (1 + z * z / n); return max(0, m - h), min(1, m + h)
def fisher(a, n, b, m):
    """Two-sided, for a of n against b of m."""
    c = math.comb; k = a + b; P = [c(n, i) * c(m, k - i) / c(n + m, k) if 0 <= k - i <= m else 0 for i in range(min(n, k) + 1)]; return min(1, sum(p for p in P if p <= P[a] * (1 + 1e-9)))

class Rewind:
    def __init__(self, command, trace, out):
        self.p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); self.trace, self.out, self.next = trace, open(out, 'a'), defaultdict(lambda: 1000)
    def tries(self, at, n, stage, base=0):
        a = self.next[at, base] + base; self.next[at, base] += n; ask = dict(id=self.trace['id'], prompt=self.trace['prompt'], output=self.trace['output'], at=[at], seeds=[a, a + n]); self.p.stdin.write(json.dumps(ask) + '\n'); self.p.stdin.flush(); R = []
        for _ in range(n):
            l = self.p.stdout.readline(); assert l, 'rewind has ended'; r = json.loads(l); r['stage'] = stage; r['kind'] = kind(r); self.out.write(json.dumps(r) + '\n'); R.append(r)
        self.out.flush(); return R

def find(trace, out, command, n, points, proof):
    end = trace['output'].index(CLOSE); R = Rewind(command, trace, out); rate = {}
    def ask(at): t = R.tries(at, n, 'search'); rate[at] = sum(r['kind'] != 'never' for r in t) / n; print(f"{at:4} {rate[at]:.2f}", dict(Counter(r['kind'] for r in t)), flush=True)
    for at in sorted({0, end // 3, 2 * end // 3, end}): ask(at)
    while len(rate) < points:
        P = sorted(rate); a, b = max(((a, b) for a, b in zip(P, P[1:]) if b - a > 1), key=lambda s: (abs(rate[s[0]] - rate[s[1]]), s[1] - s[0]), default=(0, 1)); w = max(zip(P, P[1:]), key=lambda s: abs(rate[s[0]] - rate[s[1]]))
        if w[1] - w[0] == 1 and abs(rate[w[0]] - rate[w[1]]) >= .25: break
        if b - a <= 1: break
        ask((a + b) // 2)
    P = sorted(rate); a, b = max(zip(P, P[1:]), key=lambda s: abs(rate[s[0]] - rate[s[1]])); x, y = R.tries(a, proof, 'proof', 10**6), R.tries(b, proof, 'proof', 10**6); print('proof', a, b, flush=True)

def show(path, words=None):
    T = defaultdict(lambda: defaultdict(list)); [T[r['id']][r['stage'], r['at']].append(r) for r in map(json.loads, open(path))]
    for i, P in T.items():
        print('\n' + i)
        for (stage, at), R in sorted(P.items(), key=lambda x: (x[0][0] != 'search', x[0][1])):
            c = Counter(r['kind'] for r in R); k = c['first'] + c['later']; a, b = wilson(k, len(R)); print(f"  {stage:6} word {at:3}  {k:2}/{len(R):<2} {100 * a:3.0f}-{100 * b:3.0f}%  first {c['first']:2} later {c['later']:2}  {'#' * round(20 * k / len(R)):20} {(words or {}).get(at, '')}")
        F = [R for (s, at), R in sorted(P.items()) if s == 'proof']
        if len(F) == 2: k = [sum(r['kind'] != 'never' for r in R) for R in F]; print(f"  proof: {k[0]}/{len(F[0])} against {k[1]}/{len(F[1])}, p = {fisher(k[0], len(F[0]), k[1], len(F[1])):.2g}")

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('what', choices=['find', 'show']); p.add_argument('files', nargs='+'); p.add_argument('--tries', type=int, default=16); p.add_argument('--points', type=int, default=14); p.add_argument('--proof', type=int, default=48)
    i = sys.argv.index('--') if '--' in sys.argv else len(sys.argv); a = p.parse_args(sys.argv[1:i])
    if a.what == 'find': t = json.load(open(a.files[0])); find(t, a.files[1], sys.argv[i + 1:], a.tries, a.points, a.proof)
    else: show(a.files[0], {int(k): v for k, v in json.load(open(a.files[1])).items()} if len(a.files) > 1 else None)
