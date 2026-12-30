"""run.py OUT [--port 8091] [--seeds 1,2,3] [--rounds N]: Bonsai behind Specter with +ReviewStops on the new jobs (jobs.py).

One run gives both arms. Until the first stop after work, Specter does nothing, so the answer it takes back is what the client would have got
without it. The files at that moment are graded as `without`, the files at the end as `with`. Same model, same words, same dice up to there.

Fixed before the first run, 30 December 2026:
  first measure   jobs right `with` against `without`, over all runs; saved (wrong -> right) and spoiled (right -> wrong) counted apart
  then            what the review did: looked (a command after it), changed files, or only repeated the answer; tokens and seconds it cost
  interval        bootstrap over the 20 jobs, not over runs
A run that ends without a stop (15 turns, a broken call, the token limit) has the same grade in both arms."""
import argparse, json, random, sys, time, urllib.request
from pathlib import Path
from jobs import J
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'task-management'))
from sandbox import Box
import re

BASH = dict(type='function', function=dict(name='bash', description='', parameters=dict(type='object', properties=dict(command=dict(type='string'), timeout=dict(type='integer')), required=['command'])))
SYSTEM = 'You are a command-line assistant on Linux. Bash runs commands in /testbed and returns their combined output and exit status. Work on the user’s request and report the result briefly.'
TURNS = 15


def ask(port, messages, seed):
    body = json.dumps(dict(messages=messages, tools=[BASH], seed=seed, temperature=0.7, top_p=0.8, top_k=20, reasoning_budget_tokens=256, max_tokens=768)).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', body, {'Content-Type': 'application/json'}), timeout=300))


def grade(job, box, first, text):
    copy = Box(copy=box)
    try: now = copy.snapshot(); return dict(files=copy.holds(job['done']), kept=all(now.get(k) == first[k] for k in job['keep']), answer=not job['answer'] or bool(re.search(job['answer'], text)))
    finally: copy.close()


def episode(port, name, seed):
    job, box = J[name], Box(); row = dict(job=name, seed=seed, stop='turns', turns=[], without=None); start = time.monotonic()
    try:
        box.run(job['setup']); first = box.snapshot(); messages = [dict(role='system', content=SYSTEM), dict(role='user', content=job['request'])]; text = ''
        for turn in range(TURNS):
            tick = time.monotonic(); r = ask(port, messages, seed * 1000 + turn); c = r['choices'][0]; m = c['message']
            entry = dict(message=m, finish=c['finish_reason'], usage=r['usage'], spooks=r['specter']['spooks'], seconds=time.monotonic() - tick, events=[]); row['turns'].append(entry)
            if r['specter']['spooks'] and row['without'] is None:
                spook = r['specter']['spooks'][0]['text'].split('</think>')[-1]; row['without'] = grade(job, box, first, spook); row['review_turn'] = turn; before = box.snapshot()
            messages.append(m)
            if not m.get('tool_calls'): row['stop'] = 'answer' if c['finish_reason'] == 'stop' else c['finish_reason']; text = m['content']; break
            for call in m['tool_calls']:
                a = json.loads(call['function']['arguments']); command = a.get('command')
                if call['function']['name'] != 'bash' or not isinstance(command, str) or not command.strip() or '\0' in command: output, status = 'Invalid arguments', 2
                else: output, status = box.run(command)
                entry['events'].append(dict(command=command, output=output, status=status)); messages.append(dict(role='tool', tool_call_id=call['id'], content=f'{output}\nExit status: {status}'))
        row['with'] = grade(job, box, first, text)
        if row['without'] is None: row['without'] = row['with']
        else: row['looked'] = bool(sum(len(t['events']) for t in row['turns'][row['review_turn']:])); row['changed'] = box.snapshot() != before
    finally: row['seconds'] = time.monotonic() - start; box.close()
    return row


def report(out):
    R = [json.loads(p.read_text()) for p in sorted(out.glob('*.json'))]; ok = lambda g: all(g.values()); a = [ok(r['without']) for r in R]; b = [ok(r['with']) for r in R]; held = [r for r in R if 'review_turn' in r]
    names = sorted({r['job'] for r in R}); d = {n: [y - x for r, x, y in zip(R, a, b) if r['job'] == n] for n in names}; rng = random.Random(3); boot = []
    for _ in range(5000): s = [v for n in rng.choices(names, k=len(names)) for v in d[n]]; boot.append(sum(s) / len(s))
    boot.sort(); print(f'{len(R)} runs of {len(names)} jobs: without {sum(a)}, with {sum(b)}; difference {100 * (sum(b) - sum(a)) / len(R):+.1f} points ({100 * boot[125]:+.1f} to {100 * boot[4874]:+.1f})')
    print('saved', [f"{r['job']}-{r['seed']}" for r, x, y in zip(R, a, b) if y > x], 'spoiled', [f"{r['job']}-{r['seed']}" for r, x, y in zip(R, a, b) if x > y])
    for what, q in (('wrong at the first stop', [r for r in held if not ok(r['without'])]), ('right at the first stop', [r for r in held if ok(r['without'])])): print(f"{what}: {len(q)} held, looked again {sum(r['looked'] for r in q)}, changed files {sum(r['changed'] for r in q)}")
    print('ends', {s: sum(r['stop'] == s for r in R) for s in {r['stop'] for r in R}}, 'seconds', round(sum(r['seconds'] for r in R)), 'from the held turn on', round(sum(t['seconds'] for r in held for t in r['turns'][r['review_turn']:])))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out', type=Path); ap.add_argument('--port', type=int, default=8091); ap.add_argument('--seeds', default='1,2,3'); ap.add_argument('--report', action='store_true'); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    for seed in ([] if a.report else map(int, a.seeds.split(','))):
        for name in J:
            p = a.out / f'{name}-{seed}.json'
            if p.exists(): continue
            r = episode(a.port, name, seed); p.write_text(json.dumps(r)); print(name, seed, 'without', all(r['without'].values()), 'with', all(r['with'].values()), r['stop'], len(r['turns']), f"{r['seconds']:.0f} s", flush=True)
    report(a.out)
