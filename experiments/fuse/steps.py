"""steps.py STOCK OUT --server URL: the same place, with and without the file in the receipt. Second measure of docs/plan-fuse.md.
Places: every command of a finished `stock` run that wrote a small plain file and printed nothing, exit 0. The sandbox is made again up to it; then Bonsai goes on three times, `bare`, `shown` and `quiet`, in turning order, with the same seed,
until a later command has written a plain file, or it answers, at most 6 turns. `shown` also has the sentence of `fusion` in the system text, `quiet` only the file; the receipts before the place are bare in all.
Time: writing, commands, looking, and the reading of what is new. The first request reads the whole text again, which a running job would not, so only the share of its new words is counted."""
import argparse, json, sys
from pathlib import Path
from fuse import BASE, CONTEXT, OUTPUT, SAY, Box, act, ask, bare, fuse_jobs, fused, http, look, receipt, frozen
from run import call_bash
TURNS = 6; HOW = ('bare', 'shown', 'quiet')
def places(r):
    """(turn, event) of the silent writes; what was written is known only after the commands are run again."""
    return [n for n, t in enumerate(r['turns'][:-1]) if len(t['events']) == 1 and t['events'][0]['name'] == 'bash' and not t['events'][0]['status'] and not t['events'][0]['output'].strip()]
def go(j, r, n, seen, box, how, server):
    arm = dict(shown='fusion', quiet='quiet', bare='stock')[how]; M = [dict(role='system', content=BASE + SAY[arm]), dict(role='user', content=j['request'])]; before = 0
    for m, t in enumerate(r['turns'][:n + 1]):
        M.append(t['message'])
        for c, e in zip(t['message']['tool_calls'], t['events']): M.append(dict(role='tool', tool_call_id=c['id'], content=(fused(e['output'], e['status'], seen) if how != 'bare' and m == n else bare(e['output'], e['status']))))
    # The sentence in the system text stands before the place and is not new.
    old = len(r['turns'][n]['prompt_ids']) + len(r['turns'][n]['output_ids']) + (len(json.loads(http('/tokenize', dict(content=SAY[arm]), server=server))['tokens']) if SAY[arm] else 0); T = []; end = 'turns'; secs = 0
    for k in range(TURNS):
        ids, d, _ = ask(server, M, r['seed'], k > 0)
        if d is None: end = 'context'; break
        c = d['choices'][0]; t = d['timings']; new = max(len(ids) - old, 0) if not k else None; read = t['prompt_ms'] * min(new / max(t['prompt_n'], 1), 1) if not k else t['prompt_ms']; secs += (t['predicted_ms'] + read) / 1000; e = dict(message=c['message'], finish=c['finish_reason'], new=new, read_n=t['prompt_n'], read_ms=t['prompt_ms'], write_ms=t['predicted_ms'], words=d['usage']['completion_tokens'], events=[]); T.append(e)
        if c['finish_reason'] == 'length': end = 'output_limit'; break
        M.append(c['message']); calls = c['message'].get('tool_calls') or []
        if not calls: end = 'answers'; break
        wrote = False
        for call in calls:
            w = look(box.dir); text, ev = act(box, call, arm); wrote |= look(box.dir) != w and any(look(box.dir).get(p) != w.get(p) for p in look(box.dir)); secs += ev['ran'] + ev['watched']; e['events'].append(ev); M.append(dict(role='tool', tool_call_id=call['id'], content=text))
        if wrote: end = 'writes'; break
    return dict(how=how, end=end, seconds=secs, turns=T, hold=[box.holds(p['test']) for p in j['parts']])
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('stock', type=Path); a.add_argument('out', type=Path); a.add_argument('--server', required=True); a.add_argument('--phase', default='main'); a = a.parse_args(); J = {j['id']: j for j in fuse_jobs.build(a.phase)}
    if a.phase == 'main': frozen()
    done = {(d['case'], d['seed'], d['turn']) for d in map(json.loads, a.out.open())} if a.out.exists() else set(); k = 0
    with a.out.open('a') as o:
        for p in sorted(a.stock.glob('*-stock-*.json')):
            r = json.loads(p.read_text()); j = J[r['case']]; P = set(places(r)); box = Box()
            for q in j['parts']: assert not box.run(q['setup'])[1]
            for n, t in enumerate(r['turns']):
                w = look(box.dir); off = False
                for e in t['events']:
                    if e['name'] == 'bash': got = call_bash(box, e['args'] or None); off |= got[1] != e['status']
                if n not in P: continue
                seen, rec = receipt(box.dir, w, ''); k += 1
                if off or not any(x['shown'] for x in rec) or (r['case'], r['seed'], n) in done: continue
                R = []
                for how in HOW[k % 3:] + HOW[:k % 3]:
                    b = Box(copy=box)
                    try: R.append(go(j, r, n, seen, b, how, a.server))
                    finally: b.close()
                o.write(json.dumps(dict(case=r['case'], group=r['group'], seed=r['seed'], turn=n, hold=t['events'][0]['hold'], files=rec, both=R)) + '\n'); o.flush()
            box.close()
