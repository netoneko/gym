"""overlap.py: how long Bonsai's commands take, and how long a receipt takes to read. LAB_RAW and LAB_SOCRATES as in lab.py."""
import sys,json,glob,time,re,random,statistics as st,collections
sys.path.insert(0,'.')
from lab import *
P=os.environ['LAB_RAW']+'/'
F=sorted(glob.glob(P+'chain-*.json')); R=[json.load(open(f)) for f in F]
E=[e for r in R for t in r['turns'] for e in t['events'] if e['name']=='bash']
n=len(E); q=sum(not e['output'] and e['status']==0 for e in E); bad=sum(e['status']!=0 for e in E)
print('runs',len(R),'commands',n,'silent and ok',q,'nonzero',bad,'with output and ok',n-q-bad,flush=True)
# how long commands take: every command of 10 runs by lot, in order, one at a time
D=[]
for r in random.Random(1).sample(R,10):
    b,_=replay(r,0)
    for t in r['turns'][:20]:
        for e in t['events']:
            if e['name']=='bash':
                a=time.monotonic(); call_bash(b,e['args'] or None); D.append(time.monotonic()-a)
    b.close()
D.sort(); print('command seconds: n',len(D),'median %.3f p90 %.3f p99 %.3f max %.3f'%(st.median(D),D[int(.9*len(D))],D[int(.99*len(D))],D[-1]),flush=True)
# how long a receipt takes to read
s=Socrates(os.environ['LAB_SOCRATES']); s.ask('load chain-9-plain-21 15'); s.ask('seek 48'); T=collections.defaultdict(list); W={}
long='310\n288\n234\n164\n68\nExit status: 0'
for i in range(6):
    for name,x in(('OK','OK'),('FAILED','FAILED'),('stock, silent','Exit status: 0'),('stock, 5 lines',long)):
        s.ask('reset'); s.ask('seed 2'); v=s.ask('run'); k=len(v['words'])
        a=time.monotonic(); v=s.ask('answer '+json.dumps([x])); d=time.monotonic()-a
        if i: T[name].append(d)
        W[name]=len(v['words'])-k
for k in T: print(f'{k}: {W[k]} tokens, median {st.median(T[k]):.3f} s, {min(T[k]):.3f}-{max(T[k]):.3f}')
tt=[t['seconds'] for r in R for t in r['turns']]; print('whole turn, model time: median %.2f s, mean %.2f'%(st.median(tt),st.mean(tt)))
