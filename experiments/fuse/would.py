"""would.py RAW OUT --server URL: does Bonsai still `cat` a file whose content the receipt has just shown? A look before the plan, on the old `look` runs.
At each place in `plain` where a silent write was followed by a turn of `cat` on that file, the next turn is asked again with the old words before it:
  same    the receipt as it was       told    the system text also says that receipts show changed files; the receipt as it was
  shown   told, and the receipt shows the file
Only this one receipt differs; the ones before it are bare, so the habit of catting is in the text already. One turn, no tool is run. Not the experiment."""
import argparse, json, sys
from collections import Counter
from pathlib import Path
sys.path[:0] = ['../look', '../lists', '../task-management', '../atlas']
import look; from look import arms, look_jobs, BASH, http
from scan import CAT, found
TOLD = ' The runtime also lists the files that a command wrote, with the content of small ones.'
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('raw', type=Path); a.add_argument('out', type=Path); a.add_argument('--server', required=True); a.add_argument('--every', type=int, default=1); a = a.parse_args(); J = {j['id']: j for j in look_jobs.build('main')}; C = {v: Counter() for v in ('same', 'told', 'shown')}; k = 0
    with a.out.open('w') as o:
        for p in sorted(a.raw.glob('*-plain-*.json')):
            r = json.loads(p.read_text()); H = {t['number'] for t in found(r)}
            for n in sorted(H):
                k += 1
                if (k - 1) % a.every: continue
                name = CAT.fullmatch(r['turns'][n]['events'][0]['args']['command'])[2]; body = r['turns'][n]['events'][0]['output']
                for v in C:
                    M = [dict(role='system', content=arms.BASE + (TOLD if v != 'same' else '')), dict(role='user', content=J[r['case']]['request'])]
                    for t in r['turns'][:n]:
                        M.append(t['message'])
                        for c, e in zip(t['message'].get('tool_calls') or [], t['events']): M.append(dict(role='tool', tool_call_id=c['id'], content=f"{e['output']}\nExit status: {e['status']}"))
                    if v == 'shown': M[-1]['content'] += f'\nFile written: {name} (complete, {len(body) + 1} bytes)\n{body}'
                    d = json.loads(http('/v1/chat/completions', dict(arms.SETTINGS, seed=r['seed'], messages=M, tools=[BASH], cache_prompt=False), server=a.server)); m = d['choices'][0]['message']; cmd = ''
                    for c in m.get('tool_calls') or []:
                        try: cmd = json.loads(c['function']['arguments']).get('command', '')
                        except ValueError: cmd = '?'
                    x = CAT.fullmatch(cmd); kind = 'cats it' if x and x[2] == name else 'answers' if not cmd else 'cats and more' if name in cmd and cmd.strip().startswith('cat ') and '>' not in cmd else 'goes on'
                    C[v][kind] += 1; o.write(json.dumps(dict(case=r['case'], seed=r['seed'], turn=n, variant=v, kind=kind, command=cmd, prompt_words=d['usage']['prompt_tokens'], output_words=d['usage']['completion_tokens'], timings=d.get('timings'))) + '\n'); o.flush()
    for v, c in C.items(): print(v, sum(c.values()), dict(c))
