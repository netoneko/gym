exec(open("/tmp/claude-1001/s/221205090160/scratchpad/tw2.py").read().split("lf={t:")[0])
def allsteps(rep):
    d=glob.glob(T+rep["run"])[0]
    f=glob.glob(f"{d}/*-r{rep['rep']}-{rep['task']}/requests.jsonl")
    for p in f:
        q=[x for x in map(json.loads,open(p)) if x.get("kind","turn")=="turn" and x["response"].get("choices")]
        res={m["tool_call_id"]:str(m["content"]) for x in q for m in x["request"]["messages"] if m["role"]=="tool"}
        o=[]
        for x in q:
            for c in x["response"]["choices"][0]["message"].get("tool_calls") or []:
                s=res.get(c["id"],""); y=re.search(r"\n?Exit status: (-?\d+)",s); o.append((s[:y.start()] if y else s).strip())
        return o
R=[json.loads(l) for l in open("life.jsonl")]; R=[r for r in R if r["model"]=="lfm3"]
for nm,sel in (("34 newer tasks",lambda r:r["run"].startswith("more-lfm3")),("16 older",lambda r:not r["run"].startswith("more-lfm3"))):
    v=[r for r in R if sel(r) and r["task"] in A]; z=collections.Counter(); g0=t0=g=t=0
    for r in v:
        o=allsteps(r); st_=[x for x in r["steps"] if x["event"]!="say"]
        if len(o)!=len(st_): z["skip"]+=1; continue
        c0=sum(x["cost"] for x in r["steps"]); g0+=bool(r["steps"][-1]["solved"]); t0+=c0
        for p in A[r["task"]]:
            w=1/len(A[r["task"]]); mc=p[3]; j=None
            if not p[1] and p[2]: j=next((i for i,x in enumerate(o) if norm(x)==p[2]),None)
            if j is None: g+=w*bool(r["steps"][-1]["solved"]); t+=w*(c0+mc); z["no match"]+=w
            else: g+=w*bool(st_[j]["solved"]); t+=w*(sum(x["cost"] for x in st_[:j+1])+mc); z["stop right" if st_[j]["solved"] else "stop wrong"]+=w
    n=len(v)-z["skip"]; print(nm,n,"runs | LFM3",f"{100*g0/n:.0f}% {t0/n:.1f}s {3600*g0/t0:.0f}/h | stop when both agree {100*g/n:.0f}% {t/n:.1f}s {3600*g/t:.0f}/h",{k:round(x) for k,x in z.items()})
