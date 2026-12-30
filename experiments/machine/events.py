"""events.py atlas DIR... | errands RUNS TURNS: recorded runs as lines for `shadow`. Prints only numbers and run names, no text of the runs."""
import json, sys, zlib
from pathlib import Path
key = lambda name, args: zlib.crc32((str(name) + json.dumps(args, sort_keys=True)).encode())
STATUS = dict(open=0, done=1, blocked=2)
if sys.argv[1] == 'atlas':
    for d in sys.argv[2:]:
        for p in sorted(Path(d).glob('*-typed-*.json')):
            r = json.loads(p.read_text())
            if not r.get('complete'): continue
            family = r['template'].split('-')[0]
            print('run', p.stem, 1 if family in ('reply', 'single', 'finished') else 2, int(bool(r['grade'].get('success'))), sep='\t'); seen = set()
            for t in r['turns']:
                for e in t['events']:
                    a = e['args'] or {}
                    if e['name'] == 'bash':
                        lines = {l for l in e['output'].splitlines() if l.strip()}
                        changed = e['before'] != e['after']
                        print('call', key('bash', a.get('command')), int(e['status'] == 0), int(changed), int(bool(lines - seen) or changed), sep='\t'); seen |= lines
                    elif e['name'] == 'task_add': print('add')
                    elif e['name'] == 'task_update' and str(a.get('id', '')).isdigit(): print('update', int(a['id']) - 1 if int(a['id']) else 999, STATUS.get(a.get('status'), 0), sep='\t')
            if r['stop'] == 'assistant': print('stop')
else:
    # No record of the files here: a call with a new line of output counts as a change, so repeats are held only after calls that showed nothing new.
    good = {}
    runs = Path(sys.argv[2]); last = None
    import collections
    T = collections.defaultdict(list)
    for l in open(sys.argv[3]):
        r = json.loads(l); T[r['run']].append(r)
    for run, turns in T.items():
        logs = [json.loads(l) for l in open(next((runs / run).rglob('turns.jsonl')))]
        logs = [r for r in logs if r['kind'] == 'turn' and r['response'].get('choices')]
        print('run', run, 1, 0, sep='\t')
        for t, r in zip(turns, logs):
            for c in r['response']['choices'][0]['message'].get('tool_calls') or []:
                if c['function']['name'] != 'tasks' and t['new_lines'] is not None and len(t['tools']) == 1:
                    new = int(t['new_lines'] > 0); print('call', key(c['function']['name'], c['function']['arguments']), int(t['exit'] == [0]), new, new, sep='\t')
