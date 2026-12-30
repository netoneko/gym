#!/usr/bin/env python3
"""sage-gain.py DIR: is the gain over counting more than chance? Draws whole tasks, 4,000 times. DIR holds the label and statistics files of sage-score.py."""
import random, sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
m = SourceFileLoader('score', str(Path(__file__).with_name('sage-score.py'))).load_module()
D=Path(sys.argv[1]); tr=m.read(D/'dev-labels.jsonl',D/'dev-stats.jsonl'); te=m.read(D/'frozen-labels.jsonl',D/'frozen-stats.jsonl')
task=lambda k: k.split('-')[1]
print(len({task(k) for k in te}),sorted({task(k) for k in te}))
def per(cols):
    f=m.fit([r for d in tr.values() for r in d],cols); o={}
    for k,rows in te.items():
        P=[f(x) for x,y in rows if y]; N=[f(x) for x,y in rows if not y]
        if P and N: o[k]=(sum((p>n)+.5*(p==n) for p in P for n in N),len(P)*len(N))
    return o
C=list(range(7)); base=per(C); A={n:per(C+c) for n,c in {'entropy':[7],'margin':[8],'movement':[9]}.items()}
g={}
for k in base: g.setdefault(task(k),[]).append(k)
rng=random.Random(5); T=list(g)
for n,a in A.items():
    d=[]
    for _ in range(4000):
        ks=[k for t in rng.choices(T,k=len(T)) for k in g[t]]; w=sum(base[k][1] for k in ks); d.append(sum(a[k][0]-base[k][0] for k in ks)/w)
    d.sort(); b=[(t,round(sum(a[k][0]-base[k][0] for k in g[t]),1)) for t in T]
    print(n,'gain',round(sum(a[k][0]-base[k][0] for k in base)/sum(v[1] for v in base.values()),3),'95%',round(d[100],3),round(d[3899],3),b)
# entropy alone
for n,c in {'entropy alone':[7],'margin alone':[8],'movement alone':[9]}.items():
    o=per(c); print(n,round(sum(v[0] for v in o.values())/sum(v[1] for v in o.values()),3))
