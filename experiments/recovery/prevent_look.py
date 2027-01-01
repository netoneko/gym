import json,sys,collections
d=sys.argv[1]; C={}
for l in open(d+'/receipts/receipts.jsonl'): r=json.loads(l); C[r['hash']]=r
blob=lambda h: open(f'{d}/receipts/blobs/{h}').read()
def turns(h):
  o=[]
  while h and C[h]['kind']=='turn': o.append(C[h]); h=C[h]['parent']
  return o[::-1]
R=[json.loads(l) for l in open(d+'/rows.jsonl')]
if len(sys.argv)>2:
  r=next(r for r in R if r['key']==[sys.argv[2],int(sys.argv[3]),sys.argv[4]])
  for t in turns(r['receipt'])[int(sys.argv[5]):int(sys.argv[6])]:
    w=blob(t['written_blob']); cs=json.loads(blob(t['commands_blob']))
    print(t['n'],''.join(map(str,t['passed'])),'|',(w if isinstance(w,str) else '')[:230].replace('\n','⏎'))
    for c in cs: print('     ->',c['status'],repr(c['output'][:110]))
else:
  for r in R:
    if 'same_as' in r: continue
    T=turns(r['receipt']); cmds=[json.dumps(c['args']) for t in T for c in json.loads(blob(t['commands_blob']))]; outs=[(json.dumps(c['args']),c['output']) for t in T for c in json.loads(blob(t['commands_blob']))]
    seen=set(); rep=0; same=0; s2=set()
    for c,(a,o) in zip(cmds,outs): rep+=c in seen; seen.add(c); same+=(a,o) in s2; s2.add((a,o))
    idle=sum(not t['wrote'] for t in T)
    print(*r['key'],r['end'],'turns',len(T),'cmds',len(cmds),'repeated cmd',rep,'same output',same,'no-write turns',idle, 'top',collections.Counter(cmds).most_common(1)[0][1] if cmds else 0,'RIGHT' if r['final'] else '')
