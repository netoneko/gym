import json,torch,ctypes,sys,math
torch.set_num_threads(4)
S="/tmp/claude-1001/s/221205090160/scratchpad/"; k=int(sys.argv[1])
L=ctypes.CDLL(S+"nn/adapt.so"); L.a_new.restype=ctypes.c_void_p
for f in("a_free","a_begin","a_commit","a_predict"): getattr(L,f).argtypes=[ctypes.c_void_p]+{"a_free":[],"a_begin":[ctypes.POINTER(ctypes.c_int),ctypes.c_int],"a_commit":[ctypes.c_int],"a_predict":[ctypes.POINTER(ctypes.c_int),ctypes.c_int,ctypes.POINTER(ctypes.c_float)]}[f]
def arr(x): return (ctypes.c_int*len(x))(*x)
fold=json.load(open(S+"fold.json")); R=json.load(open(S+"nn/corpus.json")); tr=[x for x in R if fold.get(x["task"],-1)!=k]
exec(open(S+"draft2.py").read().split("tasks=sorted")[0].replace("print(",'(lambda *a,**q:None)('))
full=[x for x,_ in lab]; first={}
ep=[]; prev=None; e=-1
for x in full:
    if x!=prev: e+=1; prev=x
    ep.append((x,e))
for x,e in ep: first.setdefault(x.split("-")[-2]+"-"+x.split("-")[-1],e)   # the first attempt at each task
te=[(c,o) for (c,o),t,(x,e) in zip(turns,names,ep) if fold[t]==k and first[x.split("-")[-2]+"-"+x.split("-")[-1]]==e]
ck=torch.load(S+f"nn/e{k}.pt"); sd=ck["sd"]; V=ck["V"]; H=ck["H"]; vi={t:i+1 for i,t in enumerate(V)}
g=torch.nn.GRU(H,H,batch_first=True); g.load_state_dict({a[2:]:b for a,b in sd.items() if a[:2]=="g."}); g.eval()
EI=sd["f"]@sd["i.weight"].T+sd["i.bias"]+sd["r.weight"]; EO=((sd["f"]@sd["o.weight"].T+sd["o.bias"]+sd["r.weight"])/H**.5).T
def head(y): lo=(y@sd["q.weight"].T+sd["q.bias"])@EO+sd["b"]; lo[...,0]=-1e9; p,i=torch.softmax(lo,-1).max(-1); return i,p
C=[12.7,14.2,17.8,21.8]; EX=[.15,.515,.92]
class Cal:
    def __init__(s): s.t={}
    def get(s,key,prior): h,n=s.t.get(key,(0,0)); return (h+8*prior)/(n+8)
    def add(s,key,ok): h,n=s.t.get(key,(0,0)); s.t[key]=(h+ok,n+1)
bn=lambda p:min(7,int(p*8))
pf=ctypes.c_float()
def tab(a,tail): i=L.a_predict(a,arr(tail) if tail else None,len(tail),ctypes.byref(pf)); return i,(pf.value if i>=0 else 0.)
def pick(cal,ti,tp,ni,np_,mode):
    if mode=="table": return ti,tp,None
    if mode=="nn": key=("n",bn(np_)); return ni,cal.get(key,np_),None
    if ti==ni: return ti,cal.get(("a",bn(tp),bn(np_)),1-(1-tp)*(1-np_)),None
    pt=cal.get(("t",bn(tp),bn(np_)),tp*.8); pn=cal.get(("n2",bn(tp),bn(np_)),np_*.8)
    return (ti,pt,None) if pt>=pn else (ni,pn,None)
@torch.no_grad()
def run(mode,cost):
    a=L.a_new(1); cal=Cal()
    for x in tr:                                 # the tables see what the network was trained on
        L.a_begin(a,arr(x["c"]),len(x["c"]))
        for t in x["o"]: L.a_commit(a,t)
    ms=N=d=acc=P=0; st=dict(n=0,t=0,nn=0,either=0)
    for c,o in te:
        L.a_begin(a,arr(c),len(c)); ctx=[vi.get(t,0) for t in c[-96:]]
        Y=None
        if mode!="table":
            z=torch.tensor([ctx+[vi.get(t,0) for t in o]]); Y,_=g(EI[z]); Y=Y[0,len(ctx):]; I,Pn=head(Y); I=I.tolist(); Pn=Pn.tolist()
        L.a_commit(a,o[0]); ms+=C[0]; P+=1; i=1; N+=len(o)
        while i<len(o):
            dr=[];surv=1;gain=best=0;take=0;h=None;y=None
            for q in range(3):
                ti,tp=tab(a,dr)
                if mode=="table": ni,np_=-1,0
                elif q==0: ni,np_=V[I[i-1]-1],Pn[i-1]
                else:
                    y,h=g(EI[torch.tensor([[vi.get(dr[-1],0)]])],Y[i-1][None,None] if h is None else h); a_,b_=head(y[0,0]); ni,np_=V[a_.item()-1],b_.item(); 
                    ms+=cost
                gid,p,_=pick(cal,ti,tp,ni,np_,mode)
                if gid<0: break
                surv*=p; gain+=surv; dr.append(gid)
                if gain-EX[q]>best: best=gain-EX[q]; take=q+1
                if surv<.3: break      # a deeper guess cannot pay
            dr=dr[:take]; n=0
            while n<len(dr) and i+n<len(o) and dr[n]==o[i+n]: n+=1
            ms+=C[len(dr)]+(cost if mode!="table" else 0); d+=len(dr); acc+=n; P+=1; e=min(i+n+1,len(o))
            for j in range(i,e):
                if mode!="table":
                    ti,tp=tab(a,[]); ni,np_=V[I[j-1]-1],Pn[j-1]; y0=o[j]; st["n"]+=1; st["t"]+=ti==y0; st["nn"]+=ni==y0; st["either"]+=y0 in(ti,ni)
                    if mode=="nn": cal.add(("n",bn(np_)),ni==y0)
                    elif ti==ni: cal.add(("a",bn(tp),bn(np_)),ti==y0)
                    else: cal.add(("t",bn(tp),bn(np_)),ti==y0); cal.add(("n2",bn(tp),bn(np_)),ni==y0)
                L.a_commit(a,o[j])
            i=e
    L.a_free(a); r=N/ms*1000
    s=f"  {mode:6s} nn cost {cost:.1f} ms: {r:6.1f} tok/s, drafts/token {d/N:.2f}, accepted {acc/d:.2f}"
    if st["n"]: s+="  | next token right: tables %.3f, network %.3f, either %.3f"%tuple(st[q]/st["n"] for q in("t","nn","either"))
    print(s,flush=True)
print("fold",k,len(te),"turns",sum(len(o) for _,o in te),"tokens")
run("table",0); run("nn",0); run("both",0); run("both",.3)
