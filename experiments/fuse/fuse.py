"""fuse.py PHASE OUT --server URL [--seeds ..]: does it save time if the receipt shows the files a command wrote? Plan: docs/plan-fuse.md.
stock   the old system text and the old receipt
prompt  the old receipt; one sentence asks to print a file in the command that writes it
fusion  one sentence says what is in the receipt; the receipt also shows the plain files that the command created or changed (receipt.py)
quiet   the receipt of fusion and the system text of stock: tells the file from the sentence about it
A job and seed is one block on one machine, arms in turning order. `seconds` is what a user would wait for: the model, the commands and the looking for changes. Grading, which looks after every command, is not in it."""
import argparse, hashlib, json, sys, time
from pathlib import Path
sys.path[:0] = ['../look', '../lists', '../task-management', '../atlas']
from arms import BASE, CONTEXT, OUTPUT, SETTINGS, TURNS
from episode import BASH, DECODE_ERROR, http, write_json
from sandbox import Box
from tasks import parse
from run import call_bash
from jobs import right
import fuse_jobs
from receipt import look, receipt
ARMS = ('stock', 'prompt', 'fusion', 'quiet'); SHOWS = ('fusion', 'quiet'); SEEDS = (31, 32, 33)
SAY = dict(stock='', prompt=' When a command writes a file that you want to check, print the file in the same Bash command.',
           quiet='',
           fusion=' After each command, the runtime also lists the plain files that it created or changed, with the content of small ones.')
def bare(text, st): return f'{text}\nExit status: {st}'
def fused(text, st, seen): return bare(text, st) + (f'\nRuntime observation:\n{seen}' if seen else '')
def ask(server, M, seed, cache):
    """One turn: (tokens of the prompt, the server's answer, seconds), or None if the context is full."""
    post = lambda p, r: json.loads(http(p, r, server=server)); ids = post('/tokenize', dict(content=post('/apply-template', dict(messages=M, tools=[BASH], add_generation_prompt=True))['prompt'], add_special=False, parse_special=True))['tokens']
    if len(ids) + OUTPUT > CONTEXT: return ids, None, 0
    t = time.monotonic(); r = post('/v1/chat/completions', dict(SETTINGS, seed=seed, messages=M, tools=[BASH], cache_prompt=cache)); took = time.monotonic() - t
    assert not (r.get('error') or r.get('truncated') or DECODE_ERROR.search(str(r.get('error', '')))) and r['usage']['prompt_tokens'] == len(ids), 'bad decode'
    return ids, r, took
def act(box, call, arm):
    """Runs one call: (what the model sees, the record)."""
    name, args = parse(call); t0 = time.monotonic(); w = look(box.dir) if arm in SHOWS else None; t1 = time.monotonic()
    if args is None: text, st = 'Invalid tool arguments', 2
    elif name == 'bash': text, st = call_bash(box, args)
    else: text, st = f'Error: no tool {name}', 2
    t2 = time.monotonic(); seen, record = receipt(box.dir, w, text) if arm in SHOWS else ('', []); t3 = time.monotonic()
    return fused(text, st, seen), dict(name=name, args=args or {}, output=text, status=st, observed=seen, files=record, ran=t2 - t1, watched=t1 - t0 + t3 - t2)
def episode(j, arm, seed, server, out):
    M = [dict(role='system', content=BASE + SAY[arm]), dict(role='user', content=j['request'])]; box = Box(root=out)
    row = dict(schema=3, case=j['id'], group=j['group'], arm=arm, seed=seed, turns=[], stop='turn_limit', final_text='')
    try:
        for p in j['parts']: text, st = box.run(p['setup']); assert not st, text
        for n in range(TURNS):
            ids, r, took = ask(server, M, seed, n > 0)
            if r is None: row['stop'] = 'context'; break
            c = r['choices'][0]; t = r['timings']; e = dict(number=n, prompt_ids=ids, output_ids=[x['id'] for x in c['logprobs']['content']], message=c['message'], finish=c['finish_reason'], seconds=took, read_words=t['prompt_n'], read_ms=t['prompt_ms'], write_ms=t['predicted_ms'], events=[]); row['turns'].append(e)
            if c['finish_reason'] == 'length': row['stop'] = 'output_limit'; break
            M.append(c['message']); calls = c['message'].get('tool_calls') or []
            if not calls: row['stop'] = 'assistant'; row['final_text'] = c['message'].get('content') or ''; break
            for call in calls:
                text, event = act(box, call, arm); event['hold'] = [box.holds(p['test']) for p in j['parts']]; e['events'].append(event); M.append(dict(role='tool', tool_call_id=call['id'], content=text))
        parts = [right(p, box, row['final_text']) for p in j['parts']]; row['grade'] = dict(parts=parts, share=sum(parts) / len(parts), success=all(parts), files=sorted(box.snapshot())); row['complete'] = True
    finally: box.close()
    row['seconds'] = sum(t['seconds'] + sum(e['ran'] + e['watched'] for e in t['events']) for t in row['turns']); write_json(out / f"{j['id']}-{arm}-{seed}.json", row); return row
def frozen():
    for l in open('frozen.sha256'): d, f = l.split(); assert hashlib.sha256(open(f, 'rb').read()).hexdigest() == d, f'{f} has changed'
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('phase', choices=['pilot', 'main']); a.add_argument('out', type=Path); a.add_argument('--server', required=True); a.add_argument('--seeds', type=int, nargs='*'); a = a.parse_args(); a.seeds = a.seeds or (SEEDS if a.phase == 'main' else (41, 42))
    a.out.mkdir(parents=True, exist_ok=True); p = json.loads(http('/props', server=a.server)); assert p['total_slots'] == 1 and p['model_ftype'] == 'Q2_0' and p['default_generation_settings']['n_ctx'] == CONTEXT, p
    if a.phase == 'main': frozen()
    for i, (j, s) in enumerate([(j, s) for s in a.seeds for j in fuse_jobs.build(a.phase)]):
        for arm in ARMS[(q := i % 4):] + ARMS[:q]:
            if (a.out / f"{j['id']}-{arm}-{s}.json").exists(): continue
            r = episode(j, arm, s, a.server, a.out); g = r['grade']; print(j['id'], arm, s, r['stop'], len(r['turns']), 'turns', f"{sum(g['parts'])}/{len(g['parts'])}", f"{r['seconds']:.0f} s", flush=True)
