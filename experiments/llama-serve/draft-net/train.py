import json,torch,random,sys,time,collections
torch.manual_seed(0); random.seed(0); torch.set_num_threads(8)
S="/tmp/claude-1001/s/221205090160/scratchpad/"; k=int(sys.argv[1]); H=int(sys.argv[2]); EP=int(sys.argv[3])
fold=json.load(open(S+"fold.json")); R=json.load(open(S+"nn/corpus.json"))
tr=[x for x in R if fold.get(x["task"],-1)!=k]          # never the tasks it is scored on; netbsd is in both
cnt=collections.Counter(t for x in tr for t in x["o"]); EM=torch.load(S+'nn/emb.pt'); V=EM['ids']; vi={t:i+1 for i,t in enumerate(V)}; n=len(V)+1
print("fold",k,"train turns",len(tr),"tokens",sum(len(x["o"]) for x in tr),"vocab",n,flush=True)
class M(torch.nn.Module):
    def __init__(s):
        super().__init__(); s.f=torch.nn.Parameter(torch.cat([torch.zeros(1,384),EM['P']]),requires_grad=False); s.r=torch.nn.Embedding(n,H); torch.nn.init.zeros_(s.r.weight); s.i=torch.nn.Linear(384,H); s.o=torch.nn.Linear(384,H); s.q=torch.nn.Linear(H,H); s.g=torch.nn.GRU(H,H,batch_first=True); s.d=torch.nn.Dropout(.3); s.b=torch.nn.Parameter(torch.zeros(n));
    def forward(s,x,h=None): y,h=s.g(s.d(s.i(s.f[x])+s.r(x)),h); return s.q(s.d(y))@(s.o(s.f)+s.r.weight).T/H**.5+s.b,h
m=M(); print("params",sum(p.numel() for p in m.parameters()))
CT=96;L=160
seqs=[]
for x in tr:
    a=[vi.get(t,0) for t in x["c"][-CT:]]; o=[vi.get(t,0) for t in x["o"]]
    a=[0]*(CT-len(a))+a; z=a+o
    for i in range(0,len(o),L-CT if False else L):
        w=z[i:i+CT+L+1]; mask=[0]*(CT-1)+[1]*(len(w)-CT); seqs.append((w,mask))
opt=torch.optim.AdamW(m.parameters(),lr=2e-3,weight_decay=.1); B=32; steps=EP*(len(seqs)//B+1); sch=torch.optim.lr_scheduler.OneCycleLR(opt,4e-3,total_steps=steps)
t0=time.time()
for ep in range(EP):
    random.shuffle(seqs); tot=c=0; m.train()
    for i in range(0,len(seqs),B):
        b=seqs[i:i+B]; l=max(len(w) for w,_ in b); X=torch.zeros(len(b),l,dtype=torch.long); W=torch.zeros(len(b),l-1)
        for j,(w,mk) in enumerate(b): X[j,:len(w)]=torch.tensor(w); W[j,:len(w)-1]=torch.tensor(mk[:len(w)-1],dtype=torch.float)
        Y=X[:,1:]; W=W*(Y>0)
        lo,_=m(X[:,:-1]); ls=(torch.nn.functional.cross_entropy(lo.flatten(0,1),Y.flatten(),reduction="none")*W.flatten()).sum()/W.sum().clamp(min=1)
        opt.zero_grad(); ls.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(),1.); opt.step(); sch.step(); tot+=ls.item(); c+=1
    m.eval(); hit=al=0
    with torch.no_grad():
        for x in [x for x in R if fold.get(x["task"],-1)==k][::8]:
            z=[vi.get(t,0) for t in x["c"][-CT:]+x["o"]]; lo,_=m(torch.tensor([z[:-1]])); q=lo[0,-len(x["o"]):,1:].argmax(-1)+1; y=torch.tensor(z[-len(x["o"]):]); hit+=(q==y).sum().item(); al+=len(y)
    print(f"epoch {ep} loss {tot/c:.3f} unseen-task top1 {hit/al:.3f} {time.time()-t0:.0f}s",flush=True)
torch.save(dict(sd=m.state_dict(),V=V,H=H),S+f"nn/e{k}.pt")
