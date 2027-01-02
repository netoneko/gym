import json,random,sys
from pathlib import Path
R=Path(sys.argv[1]); T=Path(sys.argv[2]); B=Path(sys.argv[3])
rows=[json.loads(l) for m in('lfm3','bonsai') for l in open(R/m/'rows.jsonl')]
rng=random.Random(91); by={}
for r in rows: by.setdefault(r['task'],[]).append(r)
key={};out=[]
def cut(s,n): s=str(s).strip(); return s if len(s)<=n else s[:n*2//3]+' […] '+s[-n//3:]
names=list(by)
for n in names:
  v=by[n]; rng.shuffle(v)
  out.append(f'\n##### {n}: '+(T/n/'instruction.md').read_text().strip())
  sol=[p for p in (T/n/'solution').glob('*')] if (T/n/'solution').exists() else []
  for p in sol: out.append('GOLD '+cut(' ; '.join(l for l in p.read_text().splitlines() if l and not l.startswith('#')),400))
  for i,r in enumerate(v):
    k=f'{n}/{"abcd"[i]}'; key[k]=(r['model'],r['arm'],r['passed'],r.get('any'),r.get('reply'))
    d=r.get('did') or []
    out.append(f'--{"abcd"[i]} end={r["end"]}')
    L=d if len(d)<=4 else d[:1]+[None]+d[-3:]
    for x in L:
      if x is None: out.append(f'   .. {len(d)-4} more'); continue
      a=x['args']; a=a.get('command') or a.get('code') or json.dumps(a) if isinstance(a,dict) else a
      out.append('  $ '+cut(a,330)+'\n  > '+cut(x['result'],330).replace('\n',' | '))
    out.append('  = '+cut(r.get('answer',''),480).replace('\n',' | '))
  f={r.get('files','') for r in v}
  out.append('FILES same' if len(f)==1 else 'FILES '+' || '.join(f'{"abcd"[i]}: '+cut(r.get('files','').replace('\n','; '),260) for i,r in enumerate(v)))
(B/'key.json').write_text(json.dumps(key)); (B/'sheet.txt').write_text('\n'.join(out))
import re
print(len('\n'.join(out)),len(names))
