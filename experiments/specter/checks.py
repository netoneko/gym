"""checks.py ATLAS_DIR OUT [--server URL] [--seeds 11,12]: which check before a stop works? A stock server, no Specter: the check is a message from the user.

For choosing only, on the atlas jobs that everybody has seen. What wins is tried once on the new jobs (jobs.py). At the first stop after work the
box is copied and each arm goes on from the same state:
  ask     one sentence: go through the request part by part and check
  facts   the request again, and what the commands really changed: every file made, changed or gone, with its content now. Made by the runner from
          the files alone. It knows nothing of the test."""
import argparse, json, re, sys, time, urllib.request
from pathlib import Path
from run import BASH, SYSTEM
from sandbox import Box

ASK = 'Before you finish: go through my request part by part and check with commands that each part is really done. Correct what is not. Then give the final answer.'


def content(data):
    if data is None: return 'folder'
    if isinstance(data, str): return f'link to {data}'
    text = data.decode(errors='replace'); return 'empty' if not text else repr(text[:300]) + (f' ... {len(data)} bytes' if len(text) > 300 else '')


def facts(request, before, after):
    L = []
    for p in sorted(set(before) | set(after)):
        a, b = before.get(p), after.get(p)
        if a == b: continue
        what = 'new' if a is None else 'gone' if b is None else 'changed' if a[1] != b[1] else f'mode {a[0] & 0o777:o} -> {b[0] & 0o777:o}'
        L.append(f'- {p}: {what}' + (f', now {content(b[1])}' if b and what != 'gone' and not what.startswith('mode') else ''))
    same = [p for p in after if before.get(p) == after[p] and after[p][1] is not None]
    return ('Automatic check before you finish. This is what your commands really changed:\n' + ('\n'.join(L[:25]) or '- nothing') + (f'\nUnchanged: {", ".join(sorted(same)[:15])}' if same else '')
            + f'\n\nThe request was: {request}\n\nCompare the two, part by part. If something is missing or wrong, correct it now with a command. If all is right, give the final answer.')


def ask(server, messages, seed):
    body = json.dumps(dict(model='lfm3', messages=messages, tools=[BASH], seed=seed, temperature=0.7, top_p=0.8, top_k=20, min_p=0, reasoning_budget_tokens=256, max_tokens=768, parallel_tool_calls=False)).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(server + '/v1/chat/completions', body, {'Content-Type': 'application/json'}), timeout=300))


def go(server, box, messages, seed, limit):
    log = []
    for turn in range(limit):
        t = time.monotonic(); c = ask(server, messages, seed * 1000 + turn)['choices'][0]; m = c['message']; messages.append(m); log.append(dict(message=m, finish=c['finish_reason'], seconds=time.monotonic() - t, events=[]))
        if not m.get('tool_calls'): return ('answer' if c['finish_reason'] == 'stop' else c['finish_reason']), log
        for call in m['tool_calls']:
            try: command = json.loads(call['function']['arguments']).get('command')
            except ValueError: command = None
            out, status = box.run(command) if isinstance(command, str) and command.strip() and '\0' not in command else ('Invalid arguments', 2)
            log[-1]['events'].append(dict(command=command, output=out, status=status)); messages.append(dict(role='tool', tool_call_id=call['id'], content=f'{out}\nExit status: {status}'))
    return 'turns', log


def grade(c, box, first, text):
    copy = Box(copy=box)
    try: now = copy.snapshot(); return copy.holds(c['done']) and all(now.get(k) == first.get(k) for k in c['keep']) and (not c['answer'] or bool(re.search(c['answer'], text)))
    finally: copy.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('atlas'); ap.add_argument('out', type=Path); ap.add_argument('--server', default='http://192.168.1.183:8080'); ap.add_argument('--seeds', default='11,12'); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, a.atlas); from cases import build
    C = [c for c in build('main') if not c['later'] and c['template'].split('-')[0] not in ('reply', 'single')]
    for seed in map(int, a.seeds.split(',')):
        for c in C:
            p = a.out / f"{c['id']}-{seed}.json"
            if p.exists(): continue
            box = Box(); row = dict(case=c['id'], seed=seed, arms={})
            try:
                box.run(c['setup']); first = box.snapshot(); M = [dict(role='system', content=SYSTEM), dict(role='user', content=c['request'])]; stop, log = go(a.server, box, M, seed, 12); text = M[-1].get('content') or ''
                row.update(stop=stop, log=log, stock=grade(c, box, first, text))
                if stop == 'answer' and len(log) > 1:
                    now = box.snapshot()
                    for arm, say in (('ask', ASK), ('facts', facts(c['request'], first, now))):
                        b = Box(copy=box)
                        try: m = [*M, dict(role='user', content=say)]; s, l = go(a.server, b, m, seed + 500, 6); row['arms'][arm] = dict(said=say, stop=s, log=l, right=grade(c, b, first, m[-1].get('content') or ''), looked=any(t['events'] for t in l), changed=b.snapshot() != now)
                        finally: b.close()
            finally: box.close()
            p.write_text(json.dumps(row)); print(c['id'], seed, stop, 'stock', row['stock'], {k: v['right'] for k, v in row['arms'].items()}, flush=True)


if __name__ == '__main__':
    main()
