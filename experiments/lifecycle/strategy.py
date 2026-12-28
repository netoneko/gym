"""strategy.py: what handing over from Ministral to LFM3 would give, from recorded runs (docs/lifecycle.md). Paths are those of the machine it ran on."""
import json,glob,collections,re,sys,statistics as st
sys.path.insert(0,"/tmp/claude-1001/s/557341086524/scratchpad/wt-gym-lfm3/experiments/tbench"); from automaton import event,step
T="/tmp/claude-1001/s/557341086524/scratchpad/tbench/"
L=collections.defaultdict(list)
for d in glob.glob(T+"stop1228-?-*")+glob.glob(T+"ver1228-lfm3-*-s2"):
    for r in map(json.loads,open(d+"/rows.jsonl")): L[r["task"],"s2" if "s2" in d else "p"].append((r["reward"],r["wall_s"]))
def lf(t):
    v=L.get((t,"s2")) or L[t,"p"]; return st.mean(x[0] for x in v),st.mean(x[1] for x in v)
S={(r["run"],r["task"]):r for r in map(json.loads,open("/tmp/claude-1001/s/221205090160/scratchpad/second.jsonl"))}
rows=[]
for run in ("ver1228-ministral-1-v0","ver1228-ministral-4-v0"):
    for r in map(json.loads,open(T+run+"/rows.jsonl")):
        q=[json.loads(l) for l in open(f"{T}{run}/{r['cond']}-r{r['rep']}-{r['task']}/requests.jsonl")]; q=[x for x in q if x.get("kind","turn")=="turn" and x["response"].get("choices")]
        M=q[-1]["request"]["messages"]; c={x["id"]:x["function"]["arguments"] for m in M for x in m.get("tool_calls") or []}; s,seen="start",set()
        for m in M:
            if m["role"]!="tool": continue
            o=str(m["content"]); x=re.search(r"\n?Exit status: (-?\d+)",o); o2=(o[:x.start()] if x else o).strip()
            try: k=json.loads(c[m["tool_call_id"]]).get("command","")
            except Exception: k=""
            s=step(s,event(k,o2,int(x[1]) if x else None,seen)); seen.add((k.strip(),o2))
        if q[-1]["response"]["choices"][0]["message"].get("tool_calls"): s="noreply"
        rows.append((r["task"],r["reward"],r["wall_s"],s,S.get((run,r["task"]))))
print(len(rows),{k:(sum(x[1] for x in rows if x[3]==k),n) for k,n in collections.Counter(x[3] for x in rows).items()})
def pol(name,f):
    g=t=h=0
    for r in rows:
        o,extra=f(r); t+=r[2]+extra
        if o: p,w=lf(r[0]); g+=p; t+=w; h+=1
        else: g+=r[1]
    n=len(rows); print(f"{name:52s} pass {100*g/n:4.0f}% {t/n:5.1f} s {3600*g/t:5.0f}/h handed over {100*h/n:.0f}%")
pol("Ministral alone",lambda r:(0,0))
g=[lf(r[0]) for r in rows]; print(f"LFM3 alone pass {100*st.mean(x[0] for x in g):.0f}% {st.mean(x[1] for x in g):.1f} s {3600*sum(x[0] for x in g)/sum(x[1] for x in g):.0f}/h")
ok={"answered","again","checked"}; vis=lambda r:r[3] not in ok
pol("visible trouble (incl. unchecked change)",lambda r:(vis(r),0))
for w in ("same","other","judge"): pol("visible trouble + second opinion: "+w,lambda r:(vis(r) or (r[4] is not None and not r[4][w]["agree"]),r[4][w]["s"] if r[4] else 0))
pol("only second opinion: same",lambda r:(r[3]!="changed" and (vis(r) or r[4] is not None and not r[4]["same"]["agree"]),r[4]["same"]["s"] if r[4] else 0))
pol("perfect detector",lambda r:(not r[1],0))
