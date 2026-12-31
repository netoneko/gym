"""Makes replay journals for `socrates --again` from the hunts of 31 December. python3 journals.py HUNTS.jsonl.xz OUT"""
import json, lzma, pathlib, sys
out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
for line in lzma.open(sys.argv[1], 'rt'):
    d = json.loads(line); name = f"{d['case']['name']}--{d['arm']}"
    # `n` was counted over the whole session; a replay counts from 0. Everything else is as it was.
    rows = [{**{k: r[k] for k in ('command', 'result', 'refused', 'took') if k in r}, 'n': n} for n, r in enumerate(d['journal'])]
    (out / f'{name}.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(name, len(rows), round(sum(r['took'] for r in rows), 1))
