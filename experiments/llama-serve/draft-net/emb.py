import sys,json,collections; sys.path.insert(0,"/tmp/claude-1001/s/557341086524/scratchpad/llama-akuma-hip/gguf-py")
import gguf,torch,numpy as np
S="/tmp/claude-1001/s/221205090160/scratchpad/nn/"
r=gguf.GGUFReader("/tmp/claude-1001/s/557341086524/scratchpad/wt-gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf")
c=collections.Counter()
for x in json.load(open(S+"corpus.json")): c.update(x["c"]); c.update(x["o"])
t={t.name:t for t in r.tensors}; print([n for n in t if "blk" not in n],t["token_embd.weight"].shape,t["token_embd.weight"].tensor_type)
e=t["token_embd.weight"]; ids=sorted(c); print("ids used",len(ids))
rows=np.asarray(e.data)[ids]; E=torch.tensor(gguf.quants.dequantize(rows,e.tensor_type).copy()).float(); print(E.shape)
mu=E.mean(0); U,Sg,Vt=torch.linalg.svd(E-mu,full_matrices=False); P=(E-mu)@Vt[:384].T; print("variance kept",(Sg[:384]**2).sum()/(Sg**2).sum()); P=P/P.std()
torch.save(dict(ids=ids,P=P),S+"emb.pt")
