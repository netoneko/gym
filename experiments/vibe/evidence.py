"""evidence.py OUT.jsonl NAME=FOLDER..: a row for each graded run, with every turn in short: what was asked last, what he wrote, his calls. No prompts."""
import glob, json, sys
import look
with open(sys.argv[1], 'w') as f:
    for a in sys.argv[2:]:
        name, d = a.split('=')
        for g in sorted(glob.glob(f'{d}/*/graded.json')):
            r = json.load(open(g)); T = [t for t in look.turns(g[:-12]) if t['asked']]
            f.write(json.dumps(dict(r, group=name, turns=[dict(at=t['at'], status=t['status'], tokens=t['reply']['use'].get('total_tokens'), given=str(t['asked']['messages'][-1].get('content'))[:600], thought=t['reply']['think'][:600], text=t['reply']['text'][:1500], calls=t['reply']['calls']) for t in T]), ensure_ascii=False) + '\n')
