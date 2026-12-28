import json,urllib.request,sys,glob
P=[json.loads(open(f).readline()) for f in sorted(glob.glob("/tmp/claude-1001/s/557341086524/scratchpad/tbench/lin1228-24-gemma.t32/*/requests.jsonl"))][:24]
n=ms=pn=pm=0
for r in P:
    q=r.get("request",r); q=q.get("body",q); q=dict(q); q.update(temperature=0,stream=False,max_tokens=200)
    if "messages" not in q: print(list(r)); sys.exit()
    o=json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18431/v1/chat/completions",json.dumps(q).encode(),{"content-type":"application/json"})))["timings"]
    n+=o["predicted_n"]; ms+=o["predicted_ms"]; pn+=o["prompt_n"]; pm+=o["prompt_ms"]
print(sys.argv[1],f"write {1e3*n/ms:.1f} tok/s ({n} tokens), read {1e3*pn/pm:.0f} tok/s ({pn})")
