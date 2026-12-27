import json,glob,re,collections
T="/tmp/claude-1001/s/557341086524/scratchpad/tbench/"
resp=[];call=[];rep=[];raw_json=0
for f in glob.glob(T+"*/*/requests.jsonl"):
    run=f.split("/")[-3]
    if not re.match(r"cpu-|full-|gpu1227-(cpu|gpu|lfm3)|quant-Q4|vk840-Q4|ws780-LFM3|tb32k|smoke|netbsd|nb8k",run): continue
    ep="/".join(f.split("/")[-3:-1]); task=f.split("/")[-2].split("-r",1)[-1].split("-",1)[-1]
    for l in open(f):
        try: r=json.loads(l)
        except: continue
        if r.get("kind","turn")!="turn" or "choices" not in r.get("response",{}): continue
        ms=r["request"]["messages"]; m=r["response"]["choices"][0]["message"]
        if ms[-1]["role"]=="tool":
            c=ms[-1]["content"]; c=c if isinstance(c,str) else json.dumps(c)
            try: j=json.loads(c); raw_json+=isinstance(j,(dict,list))
            except: pass
            resp.append((task,ep,c)); rep.append((task,ep,m.get("reasoning_content") or m.get("content") or ""))
        for c in m.get("tool_calls") or []:
            a=c["function"]["arguments"]
            try: a=json.dumps(json.loads(a),sort_keys=True,separators=(",",":")) if isinstance(a,str) else json.dumps(a,sort_keys=True,separators=(",",":"))
            except: pass
            call.append((task,ep,a))
def norm(s):
    s=re.sub(r"[A-Z][a-z]{2} +\d+ +(\d\d:\d\d|\d{4})","<DATE>",s); s=re.sub(r"\b(netoneko|root)\b","<USER>",s); return re.sub(r"\d+","<N>",s)
def lcp(a,b):
    n=0
    for x,y in zip(a,b):
        if x!=y: break
        n+=1
    return n
def report(name,X):
    print(f"\n#### {name}: {len(X)} total, {len({x for _,_,x in X})} distinct texts, median {sorted(len(x) for _,_,x in X)[len(X)//2]} chars")
    c=collections.Counter(x for _,_,x in X); print("most common whole texts:",[(n,x[:70]) for x,n in c.most_common(6)])
    for k in(5,10,20,40,80):
        p=collections.defaultdict(lambda:[0,set()])
        for t,_,x in X:
            if len(x)>=k: p[x[:k]][0]+=1; p[x[:k]][1].add(t)
        top=sorted(p.items(),key=lambda q:-q[1][0])[:3]; print(f"  first {k:2d} chars:",[(f"{100*n/len(X):.0f}%",len(ts),"tasks",x) for x,(n,ts) in top])
    d=sorted({x:t for t,_,x in X}.items()); best=max(((lcp(a[0],b[0]),a,b) for a,b in zip(d,d[1:])),key=lambda q:q[0]); print("longest prefix, two different texts:",best[0],"chars, tasks",best[1][1],best[2][1],repr(best[1][0][:160]))
    # across different tasks: longest prefix in >=2 and >=5 tasks
    for need in(2,5,10):
        lo=0
        for k in range(1,3000):
            g=collections.defaultdict(set)
            for t,_,x in X:
                if len(x)>=k: g[x[:k]].add(t)
            w=[(len(v),x) for x,v in g.items() if len(v)>=need]
            if not w: break
            lo=k; keep=max(w)[1]
        if lo: print(f"longest prefix shared by at least {need} tasks: {lo} chars {keep[:200]!r}")
print("tool responses that are JSON:",raw_json,"of",len(resp),"| tasks",len({t for t,_,_ in resp}))
report("tool responses, normalized",[(t,e,norm(x)) for t,e,x in resp]); report("tool calls (canonical JSON)",call); report("LFM3's first words after a response",rep)
suf=collections.Counter(re.sub(r"\d+","<N>",x[-15:]) for _,_,x in resp); print("\nendings:",[(f"{100*n/len(resp):.0f}%",x) for x,n in suf.most_common(3)]); print("empty output:",sum(x.strip().startswith("Exit status") for _,_,x in resp)/len(resp))
