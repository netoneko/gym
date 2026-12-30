"""events.py TRACE...: recorded runs as events for `watch` (sage-observer). Reads the atlas jobs and the short intent runs.

An event is what the tools or the task list told: a call that was made, what it returned, what the list looks like afterwards. `add`, `done` and the like
come from comparing the list before and after, not from the call's arguments. What a thought says is not read. Work is not given to a task: no run says which.
`words`: where in the turn's output the thought or the call stands, [from, to). A result has none; it reaches the model with the next prompt. The `<tool_call>`
word is the first that announces a call, not the moment it ran. An unreadable call is `malformed`, which no grammar knows."""
import hashlib, json, sys
from pathlib import Path
CLOSE, CALL = 248069, 248058
TASK = {'task_add', 'task_update', 'task_done', 'task_list'}

def listed(e):
    """The list after a call, by number: {id: (text, status)}, or None if the trace does not say."""
    if 'items' in e: return {i['id']: (i['text'], i['status']) for i in e['items']}
    if 'after' in e and 'tasks' in e['after']: return {n + 1: tuple(t) for n, t in enumerate(e['after']['tasks'])}

def told(name, ok, before, after, args):
    if not ok: return [('refused', None)]
    if name == 'task_list': return [('list', None)]
    out = []
    for i in sorted(after):
        if i not in before: out.append(('add', i))
        elif before[i][1] != after[i][1]: out.append(({'done': 'done', 'blocked': 'blocked', 'open': 'reopen'}.get(after[i][1], 'unknown status'), i))
        elif before[i][0] != after[i][0]: out.append(('update', i))
    if not out: i = args.get('id'); s = args.get('status'); out.append((s if s in ('done', 'blocked') and i in after and after[i][1] == s else 'update', i if i in after else None))
    return out

def events(path):
    raw = Path(path).read_bytes(); r = json.loads(raw); short = 'intent' in r; before = {n + 1: tuple(t) for n, t in enumerate(r['state']['before']['tasks'])} if short else {}
    yield dict(run=Path(path).stem, set='short' if short else 'long', family=r['family'] if short else r['template'], split=r['split'], seed=r['seed'], right=r['grade']['right'] if short else r['grade']['success'], trace_sha256=hashlib.sha256(raw).hexdigest(), there=[[i, t[1] != 'done'] for i, t in before.items()])
    for n, t in enumerate(r['turns']):
        o = t.get('output_ids') or []; c = o.index(CLOSE) if CLOSE in o else len(o); calls = [i for i, w in enumerate(o) if w == CALL and i > c]; E = t['events']; base = dict(turn=n)
        if c: yield dict(base, event='think', words=[0, c])
        for k, e in enumerate(E):
            name = e.get('op') or e['name']; ok = e['ok'] if 'ok' in e else e['status'] == 0; w = [calls[k], calls[k + 1] if k + 1 < len(calls) else len(o)] if k < len(calls) else None
            yield dict(base, call=k, event='propose' if name in TASK else 'invoke', tool=name, words=w)
            if name in TASK:
                after = listed(e); after = before if after is None else after
                for what, i in told(name, ok, before, after, e['args']): yield dict(base, call=k, event=what, task=i, words=None)
                before = after
            else: yield dict(base, call=k, event='success' if ok else 'failure', words=None)
        if not E and len(calls): yield dict(base, event='malformed', words=[calls[0], len(o)])
        elif not E and n == len(r['turns']) - 1 and r['stop'] in ('assistant', 'reply'): yield dict(base, event='reply', words=[c, len(o)])
    yield dict(end=r['stop'])

if __name__ == '__main__':
    for p in sys.argv[1:]:
        for e in events(p): print(json.dumps(e))
