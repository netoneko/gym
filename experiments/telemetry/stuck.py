"""Does the state of the 9B show that its next call will bring nothing new? stuck.py DIR/ with replay/ (replay.py) and turns.jsonl (turns.py) of the eight old errand runs.

Leave one run out, pairs compared only inside a run. An exploratory script, kept as it ran."""
import json,sys,numpy as np
S=sys.argv[1]
ix=json.load(open(S+'replay/index.json')); X=np.load(S+'replay/states.npy').astype(np.float32)
R=[json.loads(l) for l in open(S+'turns.jsonl')]
names=['malice/1','malice/2','malice/3','malice/r1','malice/r2','malice/r3','netbsd/1','netbsd/2']; k=-1; T={}
for r in R:
    if r['turn']==1:k+=1
    T[names[k],r['turn']]=r
def auc(y,s):
    p,n=s[y],s[~y]; return ((p[:,None]>n[None]).mean()+.5*(p[:,None]==n[None]).mean())
print('points',len(ix),X.shape)
P={(p['run'],p['turn'],p['point']):i for i,p in enumerate(ix)}
# sanity: call margin at 'after' for turns that called vs stopped
c=[(ix[P[k+('after',)]]['margin'],bool(r['tools'])) for k,r in T.items()]
print('margin>0 agrees with call/stop',np.mean([(m>0)==t for m,t in c]),'stops',sum(not t for _,t in c))
keys=[k for k,r in T.items() if r['tools'] and r['tools']!=['tasks']]
y=np.array([T[k]['new_lines']==0 for k in keys]); g=np.array([k[0] for k in keys])
text=np.array([[T[k]['prompt_tokens']/1e4,T[k]['likeness'] or 0,T[k]['thinking_chars']/1e3,(T[k]['ago'] or 0)/20,T[k]['tools']==['python'],T.get((k[0],k[1]-1),{}).get('new_lines',1)==0,k[1]/60] for k in keys],float)
def loro(F,y,lam):
    s=np.zeros(len(y))
    for h in set(g):
        a=g!=h; m,sd=F[a].mean(0),F[a].std(0)+1e-6; A=(F[a]-m)/sd; B=(F[~a]-m)/sd
        K=A@A.T/A.shape[1]; w=np.linalg.solve(K+lam*np.eye(len(K)),y[a]-y[a].mean()); s[~a]=B@A.T/A.shape[1]@w
    return s
def within(y,s):  # pairs compared only inside a run
    v=[(auc(y[g==h],s[g==h]),y[g==h].sum()*(~y[g==h]).sum()) for h in set(g) if 0<y[g==h].sum()<(g==h).sum()]
    return sum(a*w for a,w in v)/sum(w for _,w in v)
rng=np.random.default_rng(1)
print('coming call brings nothing new, n',len(y),'yes',y.sum()); print(' text measures',round(within(y,loro(text,y,.1)),3))
for pt in('start','after'):
    for j,b in enumerate((15,19,23,31)):
        F=X[[P[k+(pt,)] for k in keys],j]; s=loro(F,y,1.)
        null=[]
        if b==15:
            for _ in range(100):
                q=y.copy()
                for h in set(g): q[g==h]=np.roll(y[g==h],rng.integers(1,max(2,(g==h).sum())))
                null.append(within(q,loro(F,q,1.)))
        print(' ',pt,'block',b,round(within(y,s),3),('shifted labels 95%% %.3f'%np.quantile(null,.95)) if null else '')
