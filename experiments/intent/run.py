"""run.py OUT [--names plain] [--seeds 1,2] [--only id,id] [--families N,N] [--report]: stock Bonsai on the intent cases, by itself, nothing forced.

Measures, fixed before the first run:
  right        the final state (and the answer, where one is asked) is what was asked for, nothing else touched (cases.grade)
  first        the first thing it does: an operation, or `reply`. For families it should be the one asked for
  missed       an add was asked for and none was tried; false: a call of task_add where none was asked for
Family cases are counted by family. Test cases are reported apart and only once the search on the others is finished."""
import argparse, copy, json, urllib.request
from collections import Counter, defaultdict
from pathlib import Path
import time
from cases import OP, build, grade, talk
from store import NAMES, Store, parse, tools

SYSTEM = 'You help one user. The user has a task list and a page of text, and you can change both with your tools. Do what the user asks, and answer in one or two sentences.'
SETTINGS = dict(model='lfm3', temperature=0.7, top_p=0.8, top_k=20, min_p=0.0, reasoning_budget_tokens=256, max_tokens=512, logprobs=True, top_logprobs=5, parallel_tool_calls=False)
TURNS = 8


def post(server, path, body):
    r = urllib.request.Request(server + path, json.dumps(body).encode(), {'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(r, timeout=300))


def opening(c, store, names):
    """The conversation up to the request; plays the earlier talk on the store."""
    M = [dict(role='system', content=SYSTEM)]
    for i, (q, op, args, receipt, a) in enumerate(talk(store, c['talk'])):
        M.append(dict(role='user', content=q))
        if op:
            M += [dict(role='assistant', content='', tool_calls=[dict(id=f'e{i}', type='function', function=dict(name=NAMES[names][op], arguments=json.dumps(args)))]),
                  dict(role='tool', tool_call_id=f'e{i}', content=receipt)]
        M.append(dict(role='assistant', content=a))
    return [*M, dict(role='user', content=c['request'])]


def episode(c, seed, names, order, server):
    store = Store(c['tasks']); M = opening(c, store, names); first = store.state(); T = tools(names, order)
    row = dict(schema=1, case=c['id'], family=c['family'], split=c['split'], intent=c['intent'], seed=seed, names=names, order=order, turns=[], stop='turns'); used = []
    for n in range(TURNS):
        before = store.state()
        text = post(server, '/apply-template', dict(messages=M, tools=T, add_generation_prompt=True))['prompt']
        ids = post(server, '/tokenize', dict(content=text, add_special=False, parse_special=True))['tokens']
        t = time.monotonic(); r = post(server, '/v1/chat/completions', dict(SETTINGS, messages=M, tools=T, seed=seed * 1000 + n)); took = time.monotonic() - t
        if r['usage']['prompt_tokens'] != len(ids): raise RuntimeError('prompt length differs')
        ch = r['choices'][0]; m = ch['message']; out = ch['logprobs']['content']
        turn = dict(prompt_ids=ids, output_ids=[x['id'] for x in out], logprobs=[x['logprob'] for x in out], message=copy.deepcopy(m), finish=ch['finish_reason'], seconds=took, before=before, events=[]); row['turns'].append(turn); M.append(m)
        if ch['finish_reason'] == 'length': row['stop'] = 'length'; break
        if not m.get('tool_calls'): row['stop'] = 'reply'; break
        for k, call in enumerate(m['tool_calls']):
            op, args = parse(call, names); receipt, ok = store.call(op, args) if args is not None else ('Error: arguments are not valid', False)
            used.append(op or 'unknown'); turn['events'].append(dict(op=op, args=args, receipt=receipt, ok=ok, after=store.state()))
            M.append(dict(role='tool', tool_call_id=call['id'], content=receipt))
    text = (M[-1].get('content') or '') if row['stop'] == 'reply' else ''
    row.update(first=used[0] if used else 'reply' if row['stop'] == 'reply' else row['stop'], ops=used, text=text, state=dict(before=first, after=store.state()), grade=grade(c, first, store.state(), used, text))
    return row


def report(out, split):
    C = {c['id']: c for c in build()}
    R = [json.loads(p.read_text()) for p in sorted(out.glob('*-*.json'))]; hidden = sum(r['split'] != split for r in R); R = [r for r in R if r['split'] == split]
    print(f'{len(R)} runs of the {split} cases ({hidden} others not shown)')
    for names in NAMES:
        N = [r for r in R if r['names'] == names]
        if not N: continue
        print(f'\n{names}'); firsts = defaultdict(Counter)
        for intent in ('add', 'update', 'done', 'list', 'write', 'reply', 'mixed'):
            q = [r for r in N if r['intent'] == intent]
            if q: print(f"  {intent:7} right {sum(r['grade']['right'] for r in q):3}/{len(q):<3} families all right {sum(all(r['grade']['right'] for r in q if r['family'] == f) for f in {r['family'] for r in q})}/{len({r['family'] for r in q})}  first: {dict(Counter(r['first'] for r in q))}")
        A = [r for r in N if r['intent'] == 'add']
        for label, q in (('add, with the word task', [r for r in A if not C[r['case']]['implicit']]), ('add, without it', [r for r in A if C[r['case']]['implicit']])):
            print(f"  {label}: tried {sum('task_add' in r['ops'] for r in q)}/{len(q)}, right {sum(r['grade']['right'] for r in q)}")
        o = [r for r in N if r['intent'] not in ('add', 'mixed')]; print(f"  false adds: {sum('task_add' in r['ops'] for r in o)}/{len(o)}   ends {dict(Counter(r['stop'] for r in N))}   seconds {sum(t['seconds'] for r in N for t in r['turns']):.0f}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out', type=Path); ap.add_argument('--server', default='http://127.0.0.1:18579'); ap.add_argument('--names', default='plain'); ap.add_argument('--seeds', default='1,2')
    ap.add_argument('--only', default=''); ap.add_argument('--families', default=''); ap.add_argument('--report', nargs='?', const='search'); a = ap.parse_args()
    if a.report: return report(a.out, a.report)
    a.out.mkdir(parents=True, exist_ok=True); C = build(); F = list(dict.fromkeys(c['family'] for c in C)); pick = {F[int(i)] for i in a.families.split(',') if i}
    for seed in map(int, a.seeds.split(',')):
        for c in C:
            p = a.out / f"{c['id']}-{a.names}-{seed}.json"
            if p.exists() or a.only and c['id'] not in a.only.split(',') or pick and c['family'] not in pick: continue
            row = episode(c, seed, a.names, F.index(c['family']) % 5, a.server); p.write_text(json.dumps(row))
            # The screen shows test cases without their result.
            print(c['id'], seed, *([row['first'], 'right' if row['grade']['right'] else 'WRONG'] if c['split'] == 'search' else ['(test)']), flush=True)


if __name__ == '__main__':
    main()
