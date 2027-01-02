import json,random
from pathlib import Path
R=Path('../runs/protocol'); G=Path('../../gym-netbsd/experiments')
D={a:{r['task']:r for r in map(json.loads,open(R/f'bonsai-{a}/rows.jsonl'))} for a in('D','DE')}
rng=random.Random(17);key={};o=[]
def cut(s,n): s=str(s).strip().replace('\n',' | '); return s if len(s)<=n else s[:n*2//3]+' […] '+s[-n//3:]
for t in D['DE']:
  i=next(iter(G.glob(f'*/{t}/instruction.md'))).read_text().strip(); o.append(f'\n##### {t}: {i}')
  A=['D','DE'];rng.shuffle(A)
  for c,a in zip('ab',A):
    r=D[a][t];key[f'{t}/{c}']=(a,r['end'],r['passed']);o.append(f'--{c} ANSWER {cut(r["answer"],500)}')
    o.append('   SAVED '+cut(' ## '.join(map(str,r['saved'] if isinstance(r['saved'],list) else [r['saved']])),900)); o.append('   LAST '+cut(r['last'],500))
json.dump(key,open('dekey.json','w'));open('desheet.txt','w').write('\n'.join(o));print(len('\n'.join(o)))
