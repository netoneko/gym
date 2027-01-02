"""offline.py RUNS..: what W1 would have cut in recorded runs. For every turn: its tokens, and about where its call begins (by the share of letters before it; the thought, the words and the call are in the message)."""
import json, sys
from collections import Counter
from pathlib import Path
def turns(p):
    for l in open(p / 'receipts.jsonl'):
        r = json.loads(l)
        if r['kind'] != 'turn' or not r.get('cost'): continue
        m = json.loads((p / 'blobs' / r['message_blob']).read_text()); before = len(m.get('reasoning_content') or '') + len(m.get('content') or ''); call = sum(len(c['function']['arguments']) for c in m.get('tool_calls') or []); c = r['cost']; yield r['state'], r.get('end') or 'call', c['written'], round(c['written'] * before / max(1, before + call)) if call else c['written'], c['write'], r['state']
if __name__ == '__main__':
    n, seen = 0, set()
    for lim in (512, 1024, 2048):
        cut, lost, secs, all_ = Counter(), [], 0, 0
        for root in sys.argv[1:]:
            for p in sorted(Path(root).glob('**/receipts')):
                if not (p / 'receipts.jsonl').exists(): continue
                for s, end, w, at, sec, _ in turns(p):
                    all_ += 1
                    if at >= lim: cut[end] += 1; secs += sec * (w - lim) / w; end in ('call', 'answered') and lost.append((p.parent.name, s, end, w, at))
        print(f'{lim}: of {all_} turns {sum(cut.values())} are cut: {dict(cut)}; writing not done {secs:.0f} s'); print('   still useful without the cut:', lost[:12], len(lost))
