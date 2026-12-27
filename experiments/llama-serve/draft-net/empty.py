import json,glob,re,collections
T="/tmp/claude-1001/s/557341086524/scratchpad/tbench/"; X=[]
for f in glob.glob(T+"*/*/requests.jsonl"):
    if not re.match(r"cpu-|full-|gpu1227-(cpu|gpu|lfm3)|quant-Q4|vk840-Q4|ws780-LFM3|tb32k|smoke|netbsd|nb8k",f.split("/")[-3]): continue
    task=f.split("/")[-2].split("-r",1)[-1].split("-",1)[-1]
    for l in open(f):
        try: r=json.loads(l)
        except: continue
        if r.get("kind","turn")!="turn" or "choices" not in r.get("response",{}): continue
        ms=r["request"]["messages"]
        if ms[-1]["role"]!="tool": continue
        a=next((m["tool_calls"][-1]["function"]["arguments"] for m in reversed(ms) if m.get("tool_calls")),"{}")
        try: a=json.loads(a) if isinstance(a,str) else a; cmd=a.get("command","")
        except Exception: cmd=""
        m=r["response"]["choices"][0]["message"]; t=r["response"].get("timings",{}).get("predicted_n",0)
        X.append((task,cmd,str(ms[-1]["content"]).strip()=="Exit status: 0",t))
def silent(c):   # rule written from what the commands do, not fitted
    last=re.split(r"&&|;|\n",c.strip())[-1].strip()
    if re.search(r"-print\b|-v\b|echo|ls |cat |wc",last): return False
    if ">" in re.sub(r"2>\S+|\\>","",last) and "|" not in last.split(">")[-1]: return True
    return bool(re.match(r"(sudo )?(mv|rm|cp|mkdir|rmdir|touch|chmod|chown|ln|sed -i)\b",last) or re.search(r"-delete\b|-exec (mv|rm|cp|rmdir|sed -i|chmod)\b|xargs.* (mv|rm|rmdir|cp|sed -i)\b|\bdone$",last))
n=len(X); e=[x for x in X if x[2]]; s=[x for x in X if silent(x[1])]
print("responses",n,"| empty+0:",len(e),f"{100*len(e)/n:.0f}%","| rule fires",len(s),"right",sum(x[2] for x in s),"| empties it catches",f"{100*sum(silent(x[1]) for x in e)/len(e):.0f}%")
print("rule by task",{t:(sum(x[2] for x in s if x[0]==t),sum(1 for x in s if x[0]==t)) for t in sorted({x[0] for x in s})})
print("empties missed",collections.Counter(x[1][:80] for x in e if not silent(x[1])).most_common(6))
print("rule wrong",collections.Counter(x[1][:110] for x in s if not x[2]).most_common(6))
md=lambda v:sorted(v)[len(v)//2]
print("tokens written next: after empty median",md([x[3] for x in e]),"mean",sum(x[3] for x in e)/len(e),"| after others median",md([x[3] for x in X if not x[2]]),"mean",sum(x[3] for x in X if not x[2])/(n-len(e)))
