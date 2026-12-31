"""rank.py TRIES.jsonl: four tries after going back, on paper: the chance that one of them is right, with the places ranked by the other runs. Made after the outcomes were known."""
import json, sys
from math import comb
P=json.load(open('places.json')); T={}
for t in map(json.loads,open(sys.argv[1])): r=t['recipe']; T.setdefault((r['case'],r['turn'],r['at']),[]).append(t)
A={}
for p in P: A.setdefault(p['case'],{})[p['name']]=T[p['case'],p['turn'],p['at']]
S=lambda L:sum(t['right'] for t in L); C=list(A); names=list(dict.fromkeys(p['name'] for p in P)); allseven=['command 1/2','call','thought 3/4','thought 1/2','thought 1/4','start']
def miss(L,k): n,r=len(L),S(L); return comb(n-r,k)/comb(n,k)   # none right among k different tries
def policy(c,use):   # {place: tries}
    m=1
    for n,k in use.items(): m*=miss(A[c][n],k)
    return 1-m
rows={}
for c in C:
    rate=lambda n:sum(S(A[d][n])/len(A[d][n]) for d in C if d!=c and n in A[d])/sum(d!=c and n in A[d] for d in C)
    R=sorted(allseven,key=rate,reverse=True)
    rows[c]=dict(ranked_spread=policy(c,{n:1 for n in R[:4]}),best_only=policy(c,{R[0]:4}),start=policy(c,{'start':4}),mid=policy(c,{'thought 1/2':4}),call=policy(c,{'call':4}),half=policy(c,{'command 1/2':4}))
    print(c,'rank',R[:4],{k:round(100*v) for k,v in rows[c].items()})
print('mean of 7',{k:round(100*sum(r[k] for r in rows.values())/7) for k in rows[C[0]]})
print('close vs call, runs that have both:',{c:(S(A[c]['close']),S(A[c]['call'])) for c in C if 'close' in A[c]})
