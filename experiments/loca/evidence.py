"""evidence.py RUNS FILE: the finished runs in the folder RUNS as one file, a line per run with all its turns; prints a table."""
import glob, json, os, sys
W = open(sys.argv[2], 'w'); print('| Load | Task | Context | End | Turns | Seconds | Highest context | Repeated calls | Lookups | Wrong parameters |\n|---|---|---:|---|---:|---:|---:|---:|---:|---:|')
for f in sorted(glob.glob(sys.argv[1] + '/*/row.json')):
    r = json.load(open(f)); T = json.load(open(f.replace('row.json', 'turns.json'))); r['trace'] = [{k: t[k] for k in ('n', 'written', 'words', 'context', 'write', 'read', 'tool', 'at', 'calls', 'answers', 'answer_tokens') if k in t} for t in T]; W.write(json.dumps(r, ensure_ascii=False).replace(os.environ['LOCA'], '$LOCA') + '\n')
    end = r['end'] + (', right' if r['right'] else ', wrong' if r['verdict'] else ''); print(f"| {r['load'].upper()} | {r['family'].removesuffix('S2LEnv')} | {r['context'] // 1024}K | {end} | {r['turns']} | {r['seconds']:.0f} | {r['peak']:,} | {len(T) - len({json.dumps(t['calls']) for t in T})} | {sum(c[0] == 'describe_tool' for t in T for c in t['calls'])} | {sum(any('Input validation error' in a for a in t['answers']) for t in T)} |")
