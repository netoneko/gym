import json,collections,sys,random
R=[json.loads(l) for f in sys.argv[1:] for l in open(f)]
by={tuple(r['key']):r for r in R}; js=sorted({k[:2] for k in by if all((*k[:2],a) in by for a in 'ABCD')})
print(len(R),'rows',len(js),'complete; new runs',sum('same_as' not in r for r in R),'hours',round(sum(r['seconds'] for r in R if 'same_as' not in r)/3600,2))
for name,sel in(('all',js),('dev2',[j for j in js if j[0][:4]=='dev2']),('probe',[j for j in js if j[0][:5]=='probe'])):
  print(name,len(sel))
  for a in 'ABCD':
    X=[by[(*j,a)] for j in sel]
    print(' ',a,'right',sum(r['final'] for r in X),'parts',sum(r['passed'].count('1') for r in X),'/',sum(r['parts'] for r in X),'harm',sum(r['harm'] is not None for r in X),'held',sum(r['held'] for r in X),'wrong',sum(len(r['wrong_and_moved_on']) for r in X),'mended',sum(len(r['mended_later']) for r in X),'lost',sum(len(r['lost']) for r in X),'fail',sum(r['failed_commands'] for r in X),'cost',sum(r['cost'] for r in X),'sec',round(sum(r['seconds'] for r in X)),dict(collections.Counter(r['end'] for r in X)))
ids=sorted({j[0] for j in js}); random.seed(1)
def m(i,a): v=[by[(*j,a)]['final'] for j in js if j[0]==i]; return sum(v)/len(v)
for x,y in('BA','CA','DB','DA'):
  d=[m(i,x)-m(i,y) for i in ids]; b=sorted(sum(random.choices(d,k=len(d)))/len(d) for _ in range(5000)); print(x,'-',y,round(sum(d)/len(d),3),[round(b[125],2),round(b[4874],2)],[round(v,1) for v in d])
for j in js: print(*j,*[f"{a}:{by[(*j,a)]['passed']}{'*' if by[(*j,a)]['final'] else ''}/{by[(*j,a)]['end'][:4]}/{by[(*j,a)]['turns']}t" + ('=' if 'same_as' in by[(*j,a)] else '') for a in 'ABCD'])
print('done but not stopped (last all-right turn vs turns):')
for k,r in by.items():
  f=[n for n,p in enumerate(r['path']) if '0' not in p]
  if f and 'same_as' not in r: print(' ',*k,'first all right at turn',f[0]+1,'of',r['turns'],r['end'])
