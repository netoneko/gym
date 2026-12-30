"""longjobs.py prepare ATLAS OUT | longjobs.py read CAPTURE OUT: the frozen reader (map.py, learned on the 12 search families) on the recorded long jobs.

Nothing is learned here and nothing is changed in the model. 84 episodes of the typed arm, 454 turns, stock Bonsai. The system text asks for a checklist
when a request has several parts; the tools are bash and the task tools. Written before the first look:
 1. Does the reader work here at all? Turns whose first call is task_add against turns that begin with bash, by the score for `add`; the same for
    task_update with `update` (these jobs have no task_done; it is a status there, so `done` is shown beside it). AUC below 0.75 after the thought: it does not carry over, and the rest says nothing.
 2. Opening turns: is `add` higher for requests with several parts than for the others? AUC over templates, seeds averaged.
 3. Of the opening turns with several parts: is it higher where a list was made? And in how many without a list is `add` the first of the six?
The six do not include bash, so the first of the six is not a prediction of the act. Scores are compared only between turns of these jobs."""
import json, sys
from pathlib import Path

CLOSE, CALL = 248069, 248058
CHOSEN = {'prompt': 'l_out-14', 'think4': 'l_out-15', 'think8': 'final_output-14', 'think16': 'final_output-14', 'closed': 'attn_gated-15'}

def prepare(atlas, out):
    rows = []; out.mkdir(parents=True, exist_ok=True)
    for d in ('paired-01', 'stock-307', 'heldout-01'):
        for p in sorted((atlas / d).glob('*-typed-*.json')):
            r = json.loads(p.read_text()); listed = [e['name'] for t in r['turns'] for e in t['events'] if e['name'].startswith('task_')]
            for t in r['turns']:
                ids = t['output_ids']; close = ids.index(CLOSE) if CLOSE in ids else None; P = {'prompt': 0}
                for n in (4, 8, 16):
                    if close is not None and n < close: P[f'think{n}'] = n
                if close is not None: P['closed'] = close + 1
                calls = [e['name'] for e in t['events']]
                rows.append(dict(id=f"{p.stem}-{t['number']}", episode=p.stem, template=r['template'], split=r['split'], seed=r['seed'], turn=t['number'], first=calls[0] if calls else 'reply', planned='task_add' in listed,
                                 multi=bool(r['grade'].get('multitask', r['grade'].get('multi'))), places=P, at=sorted(set(P.values())), prompt=t['prompt_ids'], output=ids[:max(P.values())], grade=r['grade'].get('success')))
    rows.sort(key=lambda r: (r['turn'] > 0, r['turn']))
    with open(out / 'input.jsonl', 'w') as f, open(out / 'index.jsonl', 'w') as g:
        for r in rows:
            f.write(json.dumps({k: r[k] for k in ('id', 'prompt', 'output', 'at')}) + '\n'); r['prompt_words'] = len(r['prompt']); g.write(json.dumps({k: v for k, v in r.items() if k not in ('prompt', 'output')}) + '\n')
    return rows

def auc(a, b): return sum((x > y) + (x == y) / 2 for x in a for y in b) / (len(a) * len(b)) if a and b else None
def spread(a, b, rng, n=2000):
    """95% of AUCs with whole templates drawn again. a, b: {template: score}."""
    A, B = list(a.values()), list(b.values()); return sorted(auc(rng.choices(A, k=len(A)), rng.choices(B, k=len(B))) for _ in range(n))[n // 40::n * 19 // 20][:2]

def read(capture, out):
    import random, numpy as np; rng = random.Random(1)
    src = open('map.py').read(); sys.argv = ['map.py', str(capture), '--none']; M = {}; exec(src[:src.index("if '--test' not in sys.argv:")], M)
    sys.path.insert(0, '../atlas'); parts = json.loads((out / 'parts.json').read_text())
    head = json.loads(open(out / 'out.jsonl').readline()); taps, widths = head['taps'], head['widths']; start = np.cumsum([0] + widths); raw = np.memmap(out / 'values.f32', '<f4', 'r')
    done = {r['id']: r for r in map(json.loads, open(out / 'out.jsonl')) if 'id' in r}; rows = [r for r in map(json.loads, open(out / 'index.jsonl')) if r['id'] in done]; res = {'turns': len(rows)}; keep = []
    for r in rows: r['multi'] = parts[r['template']] > 0; r['score'] = {}
    for place, tap in CHOSEN.items():
        tr = M['have'](M['runs']('search', ['plain']), place); y = M['label'](tr); R = [r for r in rows if place in r['places']]; k = taps.index(tap)
        X = np.stack([raw[done[r['id']]['offset'] // 4 + r['at'].index(r['places'][place]) * start[-1] + start[k]:][:widths[k]] for r in R]).astype(np.float32)
        S = M['answer'](np.concatenate([M['values'](tr, place, tap), X]), np.arange(len(tr)), np.arange(len(tr), len(tr) + len(R))) @ (2. * np.eye(6)[y] - 1)
        for r, s in zip(R, S): r['score'][place] = {o: float(v) for o, v in zip(M['OPS'], s)}
        g = lambda op, f: [r['score'][place][op] for r in R if f(r)]; o = {'n': len(R)}
        o['1 add: task_add against bash'] = auc(g('add', lambda r: r['first'] == 'task_add'), g('add', lambda r: r['first'] == 'bash'))
        for op in ('update', 'done'): o[f'1 {op}: task_update against bash'] = auc(g(op, lambda r: r['first'] == 'task_update'), g(op, lambda r: r['first'] == 'bash'))
        o['1 reply: reply against bash'] = auc(g('reply', lambda r: r['first'] == 'reply'), g('reply', lambda r: r['first'] == 'bash'))
        O = [r for r in R if r['turn'] == 0]; mean = lambda Q: {t: float(np.mean([r['score'][place]['add'] for r in Q if r['template'] == t])) for t in {r['template'] for r in Q}}
        a, b = mean([r for r in O if r['multi']]), mean([r for r in O if not r['multi']]); o['2 several parts against others'] = [auc(list(a.values()), list(b.values())), *spread(a, b, rng)]; o['2 n'] = [len(a), len(b)]
        P, N = [r for r in O if r['multi'] and r['planned']], [r for r in O if r['multi'] and not r['planned']]; o['3 list made against not'] = auc([r['score'][place]['add'] for r in P], [r['score'][place]['add'] for r in N]); o['3 n'] = [len(P), len(N)]
        top = lambda Q: {x: sum(max(r['score'][place], key=r['score'][place].get) == x for r in Q) for x in M['OPS']}; o['3 first of six, list'] = top(P); o['3 first of six, no list'] = top(N); o['2 first of six, others'] = top([r for r in O if not r['multi']]); res[place] = o
    (out / 'read.json').write_text(json.dumps(dict(result=res, rows=[{k: r[k] for k in ('id', 'template', 'turn', 'first', 'multi', 'planned', 'score')} for r in rows]), indent=1))
    for p, o in res.items(): print(p, json.dumps(o))

if __name__ == '__main__' and sys.argv[1] == 'prepare':
    R = prepare(Path(sys.argv[2]), Path(sys.argv[3])); from collections import Counter
    print(len(R), 'turns', sum(len(r['prompt']) for r in R), 'prompt words', sum(len(r['output']) for r in R), 'written'); print(Counter(r['first'] for r in R)); print('opening', Counter((r['multi'], r['planned'], r['first']) for r in R if r['turn'] == 0))
elif __name__ == '__main__': read(Path(sys.argv[2]), Path(sys.argv[3]))
