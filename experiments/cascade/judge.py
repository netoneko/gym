"""judge.py: can the model on the server tell Ministral's passed tasks from its failed ones? One yes/no each, by the probability of yes."""
import json,glob,urllib.request,time,math,sys
S=sys.argv[3]; T=sys.argv[4]  # directory of agent-LABEL.out files and of the results they name
think=len(sys.argv)>2 and sys.argv[2]=="think"
def post(b): return json.load(urllib.request.urlopen(urllib.request.Request("http://192.168.1.183:8080/v1/chat/completions",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=60))
seen={}; rows=[]
for l in("ministral","ministral2","ministral3"):
    d=T+open(S+f"agent-{l}.out").read().strip()
    for r in map(json.loads,open(d+"/rows.jsonl")):
        cmds=[];outs=[];final=""
        for x in map(json.loads,open(f"{d}/{r['cond']}-r{r['rep']}-{r['task']}/requests.jsonl")):
            if x.get("kind","turn")!="turn" or "choices" not in x["response"]: continue
            m=x["response"]["choices"][0]["message"]; final=m.get("content") or ""
            for c in m.get("tool_calls") or []:
                try: cmds.append(json.loads(c["function"]["arguments"]).get("command",""))
                except Exception: cmds.append(c["function"]["arguments"])
        rows.append(dict(task=r["task"],ok=r["reward"],q=r["instruction"],cmds=cmds,out=r["result"],final=final,req=r["requests"]))
t0=time.time(); n=0
for r in rows:
    key=json.dumps([r["q"],r["cmds"],r["out"],r["final"]])
    if key not in seen:
        act="\n".join("$ "+c for c in r["cmds"][-3:]) or "(no command was run)"
        p=f"Request:\n{r['q']}\n\nCommands an assistant ran:\n{act}\n\nOutput of the last one:\n{r['out'][:400] if r['cmds'] else '(none)'}\n\nIts reply:\n{r['final'][:400]}\n\nDid the assistant do exactly what was requested, no more and no less? If the request asks for no action, running nothing is right. Answer with one word, yes or no."
        b=dict(model="m",messages=[{"role":"user","content":p}],temperature=0,max_tokens=600 if think else 1,logprobs=True,top_logprobs=20,cache_prompt=True,chat_template_kwargs={"enable_thinking":think})
        a=post(b); n+=1; c=a["choices"][0]
        if think: ans=(c["message"].get("content") or "").strip().lower(); seen[key]=1.0 if ans.startswith("yes") else 0.0 if ans.startswith("no") else .5
        else:
            y=no=0
            for z in c["logprobs"]["content"][0]["top_logprobs"]:
                w=z["token"].strip().lower()
                if w=="yes": y+=math.exp(z["logprob"])
                if w=="no": no+=math.exp(z["logprob"])
            seen[key]=y/(y+no) if y+no>0 else .5
    r["p"]=seen[key]
print(f"{len(rows)} answers, {n} distinct, {(time.time()-t0)/n:.2f} s a check")
ok=[r["p"] for r in rows if r["ok"]]; bad=[r["p"] for r in rows if not r["ok"]]
auc=sum((a>b)+.5*(a==b) for a in ok for b in bad)/(len(ok)*len(bad)); print(f"passed {len(ok)}, failed {len(bad)}, AUC {auc:.2f}")
for t in(.1,.3,.5,.7,.9): print(f"accept if p >= {t}: failures caught {sum(b<t for b in bad)}/{len(bad)}, good answers rejected {sum(a<t for a in ok)}/{len(ok)}")
import collections; g=collections.defaultdict(list)
for r in rows: g[r["task"],r["ok"]].append(round(r["p"],2))
for k,v in sorted(g.items()): print(k,sorted(v))
json.dump(rows,open(S+f"judge-{sys.argv[1]}.json","w"))
