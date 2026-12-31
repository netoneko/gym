"""scan.py RUNS...: how often does Bonsai write a file, get an empty receipt, and spend a whole turn on `cat` of that file? RUNS: .jsonl.xz files or directories of .json.
Adjacent turns with one bash event each; first: exit 0, blank output, the path right after a > or tee; second: exit 0, nothing but `cat X.txt`, at most 1,024 characters back.
A reading of the text, not proof that a file changed, and the size of an opportunity, not a speedup. The time is that of the cat turn alone."""
import json, lzma, re, sys
from collections import defaultdict
from pathlib import Path
CAT = re.compile(r'\s*cat\s+(["\']?)(?:/testbed/)?([\w.-]+(?:/[\w.-]+)*\.txt)\1\s*'); BASH = lambda t: len(t['events']) == 1 and t['events'][0]['name'] == 'bash' and t['events'][0]
def load(f): f = Path(f); return [json.loads(p.read_text()) for p in sorted(f.glob('*.json'))] if f.is_dir() else [json.loads(l) for l in lzma.open(f, 'rt')]
def found(r):
    """The cat turns that follow a silent write of the same file."""
    for a, b in zip(r['turns'], r['turns'][1:]):
        x, y = BASH(a), BASH(b)
        if not x or not y or x['status'] or y['status'] or x['output'].strip() or len(y['output']) > 1024: continue
        m = CAT.fullmatch(str(y['args'].get('command', '')))
        if m and re.search(rf'(>\s*|\btee\s+(-a\s+)?)["\']?(/testbed/)?{re.escape(m[2])}(?![\w./-])', str(x['args'].get('command', ''))): yield b
if __name__ == '__main__':
    for f in sys.argv[1:]:
        S = defaultdict(lambda: [0, 0, 0, 0., 0.])
        for r in load(f):
            C = list(found(r))
            for k in ('all', f"arm {r['arm']}", f"group {r['group']}"): s = S[k]; s[0] += 1; s[1] += len(r['turns']); s[2] += len(C); s[3] += sum(t['seconds'] for t in C); s[4] += r['seconds']
        print(Path(f).parent.name + '/' + Path(f).name); [print(f'  {k:14} runs {n:4}  turns {t:5}  pairs {c:4}  cat turns {a:8.1f} s of {b:9.1f} s = {100 * a / b:.2f}%') for k, (n, t, c, a, b) in sorted(S.items())]
