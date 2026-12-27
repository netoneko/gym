import json,glob,urllib.request,re
from concurrent.futures import ThreadPoolExecutor
T="/tmp/claude-1001/s/557341086524/scratchpad/tbench/"
def post(p,b):
    for k in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request("http://192.168.1.183:8080"+p,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=60))
        except Exception as e: err=e
    raise err
tok=lambda s:post("/tokenize",{"content":s,"add_special":False,"parse_special":True})["tokens"]
runs=[r for r in sorted({f.split("/")[-3] for f in glob.glob(T+"*/*/requests.jsonl")}) if re.match(r"cpu-|full-|gpu1227-(cpu|gpu|lfm3)|nb8k|netbsd|quant-Q4|smoke|tb32k|vk840-Q4|ws780-LFM3",r)]
jobs=[];seen=set()
for r in runs:
    for f in sorted(glob.glob(T+r+"/*/requests.jsonl")):
        for l in open(f):
            try: x=json.loads(l)
            except: continue
            if x.get("kind","turn")!="turn" or "choices" not in x.get("response",{}): continue
            m=x["response"]["choices"][0]["message"]
            try: tc="".join(json.dumps({"name":c["function"]["name"],"arguments":json.loads(c["function"]["arguments"]) if isinstance(c["function"]["arguments"],str) else c["function"]["arguments"]}) for c in m.get("tool_calls") or [])
            except Exception: continue
            o=(m.get("reasoning_content") or "")+("</think>\n" if m.get("reasoning_content") else "")+(m.get("content") or "")+(("<|tool_call_start|>"+tc+"<|tool_call_end|>") if tc else "")
            if o in seen or not o: continue
            seen.add(o); jobs.append((r,f.split("/")[-2],x["request"],o))
print(len(runs),"runs",len(jobs),"turns",flush=True)
def do(j):
    r,t,q,o=j
    try: a=post("/apply-template",{k:q[k] for k in("messages","tools") if k in q})["prompt"]; return dict(run=r,task=t.split("-")[-1],c=tok(a)[-600:],o=tok(o))
    except Exception as e: return None
with ThreadPoolExecutor(4) as ex: R=[x for x in ex.map(do,jobs) if x]
json.dump(R,open("corpus.json","w")); print(len(R),sum(len(x["o"]) for x in R))
import collections; c=collections.Counter()
for x in R: c[x["task"]]+=len(x["o"])
print(c)
