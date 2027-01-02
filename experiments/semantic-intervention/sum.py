"""sum.py ROWS..: totals by model and arm, old grade only. No task names with results."""
import json,sys
from math import comb
R=[json.loads(l) for f in sys.argv[1:] for l in open(f)]; bad=[r for r in R if r['end']=='broken']; R=[r for r in R if r['end']!='broken']
def p(a,b): n=a+b; return min(1,2*sum(comb(n,i) for i in range(min(a,b)+1))/2**n) if n else 1
for m in('lfm3','bonsai','both'):
    X={(r['model'],r['task'],r['arm']):r for r in R if m in('both',r['model'])}; T=sorted({k[:2] for k in X}); print(f'\n{m}: {len(T)} tasks')
    for a in 'ABCDE':
        V=[X[t+(a,)] for t in T]; s=sum(X[t+(a,)]['grade'] and not X[t+('A',)]['grade'] for t in T); l=sum(X[t+('A',)]['grade'] and not X[t+(a,)]['grade'] for t in T); g=sum(v['grade'] for v in V); w=sum(v['worker'] for v in V); q=sum(v['review'] for v in V)
        print(a,'right',g,'saved',s,'spoiled',l,'p',round(p(s,l),2),'worker s',round(w),'review s',round(q),'s per right',round((w+q)/max(1,g)),'glm in/out',sum(v['glm_read'] for v in V),sum(v['glm_wrote'] for v in V))
    F=[X[t+('A',)]['first'] for t in T]; L=[X[t+('C',)]['last'] for t in T]; c=lambda V:{k:V.count(k) for k in('accept','reject','unsure','abstained',None) if V.count(k)}; print('first',c(F),'stepped in',sum(X[t+('B',)]['stepped_in_first'] for t in T),'| end',c(L),'corrected',sum(X[t+('C',)]['stepped_in_last'] for t in T))
    S=[t for t in T if X[t+('B',)]['stepped_in_first']]; print('where B stepped in: A',sum(X[t+('A',)]['grade'] for t in S),'B',sum(X[t+('B',)]['grade'] for t in S),'E',sum(X[t+('E',)]['grade'] for t in S),'of',len(S))
    rej=lambda k,w:[X[t+(w,)]['grade'] for t in T if X[t+('A' if k=='first' else 'C',)][k]=='reject']; a=rej('last','A'); print('her no at the end: baseline wrong',a.count(False),'baseline right',a.count(True),'; baseline wrong in all',sum(not X[t+('A',)]['grade'] for t in T))
print('\nbroken',len(bad))
