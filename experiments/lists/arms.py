"""arms.py PHASE OUT --server URL --part K/N [--seeds ..]: does a list help? Four arms on the same jobs and seeds, stock Bonsai.

bash   only bash; the system text says nothing of lists
free   the task tools and the old system text: make a checklist first, update it. The list starts empty; making it is Bonsai's choice
given  the task tools, and the list is already there: the request's own sentences, one a task. The system text asks to update it
text   only bash; the same sentences once more as numbered text at the end of the request. Tells a list to work with from saying it twice
A job and seed is one block: all four arms run on the same machine, in turning order. Grading runs after the last word and is never shown."""
import argparse, json, sys, time
from pathlib import Path
sys.path[:0] = ['../task-management', '../atlas']
from episode import BASH, DECODE_ERROR, http, write_json
from sandbox import Box
from tasks import Typed, parse
from run import CONTEXT, SETTINGS as OLD, call_bash
import jobs
ARMS = ('bash', 'free', 'given', 'text'); TURNS = 100; OUTPUT = 1024; SETTINGS = dict(OLD, max_tokens=OUTPUT); SEEDS = (11, 12, 13)
BASE = 'You are a command-line assistant on Linux. Bash runs commands in /testbed and returns their combined output and exit status. Work on the user’s request and report the result briefly.'
HAVE = 'Your checklist for this request is already made. Use the task tools, which are separate from Bash, to update it as you finish each part.'

def start(j, arm):
    book = Typed(); lines = [p['text'] for p in j['parts']]; user = j['request']
    if arm == 'given':
        for t in lines: assert book.call('task_add', dict(text=t), 0)[1] == 0
        user += '\n\nYour checklist:\n' + '\n'.join(map(book.show, book.items))
    if arm == 'text': user += '\n\nThe parts:\n' + '\n'.join(f'{i}. {t}' for i, t in enumerate(lines, 1))
    system = BASE + {'free': ' ' + Typed.prompt, 'given': ' ' + HAVE}.get(arm, '')
    return book, [dict(role='system', content=system), dict(role='user', content=user)], [BASH, *(book.tools if arm in ('free', 'given') else [])]

def episode(j, arm, seed, server, out):
    t0 = time.monotonic(); book, M, tools = start(j, arm); post = lambda p, r: json.loads(http(p, r, server=server)); box = Box(root=out)
    row = dict(schema=2, case=j['id'], template=j['template'], group=j['group'], split=j['split'], arm=arm, seed=seed, server='yoga' if '127.0.0.1' not in server else 'ryzen', there=[dict(t) for t in book.items], turns=[], stop='turn_limit', final_text='')
    try:
        for p in j['parts']:
            text, st = box.run(p['setup']); assert not st, text
        for n in range(TURNS):
            ids = post('/tokenize', dict(content=post('/apply-template', dict(messages=M, tools=tools, add_generation_prompt=True))['prompt'], add_special=False, parse_special=True))['tokens']
            if len(ids) + OUTPUT > CONTEXT: row['stop'] = 'context'; break
            tick = time.monotonic(); r = post('/v1/chat/completions', dict(SETTINGS, seed=seed, messages=M, tools=tools, cache_prompt=n > 0)); took = time.monotonic() - tick
            assert not (r.get('error') or r.get('truncated') or DECODE_ERROR.search(str(r.get('error', '')))) and r['usage']['prompt_tokens'] == len(ids), 'bad decode'
            c = r['choices'][0]; e = dict(number=n, prompt_ids=ids, output_ids=[t['id'] for t in c['logprobs']['content']], message=c['message'], finish=c['finish_reason'], seconds=took, events=[]); row['turns'].append(e)
            if c['finish_reason'] == 'length': row['stop'] = 'output_limit'; break
            M.append(c['message']); calls = c['message'].get('tool_calls') or []
            if not calls: row['stop'] = 'assistant'; row['final_text'] = c['message'].get('content') or ''; break
            for call in calls:
                name, args = parse(call)
                if args is None: text, st = 'Invalid tool arguments', 2
                elif name == 'bash': text, st = call_bash(box, args)
                elif len(tools) > 1: text, st = book.call(name, args, n)
                else: text, st = f'Error: no tool {name}', 2
                # Which parts hold right now: only for the record.
                e['events'].append(dict(name=name, args=args or {}, output=text, status=st, items=[dict(t) for t in book.items], hold=[box.holds(p['test']) for p in j['parts']] if name == 'bash' else None))
                M.append(dict(role='tool', tool_call_id=call['id'], content=f'{text}\nExit status: {st}'))
        parts = [jobs.right(p, box, row['final_text']) for p in j['parts']]
        row['grade'] = dict(parts=parts, share=sum(parts) / len(parts), success=all(parts), files=sorted(box.snapshot())); row['complete'] = True
    finally: box.close()
    row['seconds'] = time.monotonic() - t0; write_json(out / f"{j['id']}-{arm}-{seed}.json", row); return row

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('phase', choices=['pilot', 'main']); a.add_argument('out', type=Path); a.add_argument('--server', required=True); a.add_argument('--part', default='0/1'); a.add_argument('--seeds', type=int, nargs='*', default=SEEDS); a = a.parse_args()
    k, n = map(int, a.part.split('/')); a.out.mkdir(parents=True, exist_ok=True); p = json.loads(http('/props', server=a.server)); assert p['total_slots'] == 1 and p['model_ftype'] == 'Q2_0' and p['default_generation_settings']['n_ctx'] == CONTEXT, p
    if a.phase == 'main':
        import hashlib
        for l in open('frozen.sha256'): d, f = l.split(); assert hashlib.sha256(open(f, 'rb').read()).hexdigest() == d, f'{f} has changed'
    B = [(j, s) for s in a.seeds for j in jobs.build(a.phase)]
    for i, (j, s) in enumerate(B):
        if i % n != k: continue
        for arm in ARMS[(q := (i // n) % 4):] + ARMS[:q]:
            if (a.out / f"{j['id']}-{arm}-{s}.json").exists(): continue
            r = episode(j, arm, s, a.server, a.out); g = r['grade']; print(j['id'], arm, s, r['stop'], len(r['turns']), 'turns', f"{sum(g['parts'])}/{len(g['parts'])}", f"{r['seconds']:.0f} s", flush=True)
