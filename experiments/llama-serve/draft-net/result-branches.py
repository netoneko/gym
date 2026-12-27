import json,re,glob,collections,urllib.request,time
from concurrent.futures import ThreadPoolExecutor
s=open("prefix.py").read(); exec(s[:s.index('print("tool responses that are JSON')])
def post(p,b): return json.load(urllib.request.urlopen(urllib.request.Request("http://192.168.1.183:8080"+p,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=60))
ex=re.compile(r"\n?Exit status: (-?\d+)\s*$")
def split(x):
    m=ex.search(x); return (m.group(1) if m else "?"),(x[:m.start()] if m else x)
first=lambda x:"Exit status: %s\n%s"%split(x)
def srt(x): c,b=split(x); return f"Exit status: {c}\n"+"\n".join(sorted(b.split("\n")))
def lossy(x): c,b=split(x); return f"Exit status: {c}\n"+"\n".join(sorted(norm(b).split("\n")))
END="<|im_end|>\n<|im_start|>assistant\n<think>"
V={"as sent today":lambda x:x,"exit status first":first,"+ lines sorted":srt,"+ values blanked (loses facts)":lossy}
def pick(train,B):   # train: (task, tokens). B short branches chosen by whole matches, tasks weighted equally, + 1 long shared prefix
    per=collections.Counter(t for t,_ in train); w=collections.defaultdict(float); ts=collections.defaultdict(set)
    for t,x in train: w[x]+=1/per[t]; ts[x].add(t)
    short=sorted(w,key=lambda x:(-len(ts[x]),-w[x]))[:B]
    pre=collections.defaultdict(set)
    for x in w:
        for k in range(1,min(len(x),200)+1): pre[x[:k]]|=ts[x]
    sh=[p for p,v in pre.items() if len(v)>=3]; return short,[max(sh,key=len)] if sh else []
V={"as sent today":lambda x:x,"exit status first":first,"+ lines sorted":srt,"+ values blanked (loses facts)":lossy}
for name,f in V.items():
    X=[(t,e,f(x)[:6000]+END) for t,e,x in resp]; u=sorted({x for *_,x in X})
    with ThreadPoolExecutor(4) as p: tk=dict(zip(u,p.map(lambda q:tuple(post("/tokenize",{"content":q,"add_special":False,"parse_special":True})["tokens"]),u)))
    for B,lg in((1,0),(5,0),(5,1),(20,1)):
        m=full=cnt=0; per=[]; byt=[]
        for t in sorted({t for t,*_ in X}):
            sh,lo=pick([(a,tk[x]) for a,_,x in X if a!=t],B); br=sh+(lo if lg else []); fw=c1=0
            for a,_,x in X:
                if a==t: z=tk[x]; k=max([lcp(z,b) for b in br]+[0]); m+=k; fw+=k==len(z); c1+=1; per.append(k)
            full+=fw; cnt+=c1; byt.append(fw/c1)
        per.sort(); print(f"{name:32s} {B:2d} short{' + long' if lg else '       '}: whole right {100*full/cnt:4.1f}% (tasks averaged {100*sum(byt)/len(byt):4.1f}%), matched tokens median {per[len(per)//2]} mean {m/cnt:.1f}",flush=True)
    print("     length: median",sorted(len(tk[x]) for *_,x in X)[len(X)//2])
