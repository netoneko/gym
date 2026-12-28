import json,glob,collections,re,sys,itertools,statistics as st
sys.path.insert(0,"/tmp/claude-1001/s/557341086524/scratchpad/wt-gym-lfm3/experiments/tbench"); from automaton import event,step
T="/tmp/claude-1001/s/557341086524/scratchpad/tbench/"
norm=lambda s:"\n".join(sorted(re.sub(r"\s+"," ",re.sub(r"(^|\s)(\./|/testbed/?)",r"\1",l)).strip() for l in s.strip().split("\n")))
A=collections.defaultdict(list)
for d in glob.glob(T+(sys.argv[1] if len(sys.argv)>1 else "stop1228-?-*")):
    for r in map(json.loads,open(d+"/rows.jsonl")):
        if r["task"].startswith(("wait","watch")): continue
        q=[json.loads(l) for l in open(f"{d}/{r['cond']}-r{r['rep']}-{r['task']}/requests.jsonl")]; q=[x for x in q if x.get("kind","turn")=="turn" and x["response"].get("choices")]
        M=q[-1]["request"]["messages"]; ch=False; last=None; c={x["id"]:x["function"]["arguments"] for m in M for x in m.get("tool_calls") or []}
        for m in M:
            if m["role"]!="tool": continue
            o=str(m["content"]); y=re.search(r"\n?Exit status: (-?\d+)",o); last=(o[:y.start()] if y else o).strip()
            try:k=json.loads(c[m["tool_call_id"]]).get("command","")
            except Exception:k=""
            ch|=event(k,last,0,())=="change"
        A[r["task"]].append((r["reward"],ch,norm(last or ""),r["wall_s"]))
L=A; A=collections.defaultdict(list)
for d in glob.glob(T+"ver1228-ministral-*-v0"):
    for r in map(json.loads,open(d+"/rows.jsonl")):
        q=[json.loads(l) for l in open(f"{d}/{r['cond']}-r{r['rep']}-{r['task']}/requests.jsonl")]; q=[x for x in q if x.get("kind","turn")=="turn" and x["response"].get("choices")]
        M=q[-1]["request"]["messages"]; ch=False; last=None; c={x["id"]:x["function"]["arguments"] for m in M for x in m.get("tool_calls") or []}; s,seen="start",set()
        for m in M:
            if m["role"]!="tool": continue
            o=str(m["content"]); y=re.search(r"\n?Exit status: (-?\d+)",o); last=(o[:y.start()] if y else o).strip()
            try:k=json.loads(c[m["tool_call_id"]]).get("command","")
            except Exception:k=""
            e=event(k,last,int(y[1]) if y else None,seen); s=step(s,e); seen.add((k.strip(),last)); ch|=event(k,last,0,())=="change"
        A[r["task"]].append((r["reward"],ch or s not in("answered","again","start"),norm(last or ""),r["wall_s"]))
lf={t:(st.mean(x[0] for x in v),st.mean(x[3] for x in v)) for t,v in L.items()}; N=len(A)
print("tasks",N,"LFM3 alone",f"{100*sum(lf[t][0] for t in A)/N:.0f}% {sum(lf[t][1] for t in A)/N:.1f}s {3600*sum(lf[t][0] for t in A)/sum(lf[t][1] for t in A):.0f}/h")
for k in (1,2,3,4):
    g=w=h=acc=right=0
    for t,v in A.items():
        P=list(itertools.permutations(v,k)); z=1/len(P)
        for p in P:
            w+=z*sum(x[3] for x in p)
            if any(x[1] for x in p) or len({x[2] for x in p})>1: g+=z*lf[t][0]; w+=z*lf[t][1]; h+=z
            else: acc+=z; right+=z*p[0][0]; g+=z*p[0][0]
    print(f"Ministral x{k}, all agree or LFM3: pass {100*g/N:.0f}% {w/N:.1f}s {3600*g/w:.0f}/h handed over {100*h/N:.0f}% accepted answers right {100*right/acc:.0f}%")
print("wrong but unanimous",[(t,v[0][2][:50]) for t,v in A.items() if len({x[2] for x in v})==1 and not any(x[1] for x in v) and not any(x[0] for x in v)])
# cross check: Ministral's and LFM3's printed answers
c=collections.Counter()
for t in A:
    for a in A[t]:
        for b in L[t]:
            if not a[1] and not b[1]: c[a[2]==b[2],a[0],b[0]]+=1
print("cross (agree, ministral right, lfm3 right)",dict(c))
