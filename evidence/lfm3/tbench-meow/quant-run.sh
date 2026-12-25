#!/bin/bash
# For each model: restart the yoga's llama-server with it, run the 16 tasks twice (two-slot compaction at 12k).
cd /tmp/claude-1001/s/557341086524/scratchpad/tbench
for q in Q4_K_M Q3_K_M Q2_K; do
  python3 - $q <<'PY'
import subprocess,sys,time
q=sys.argv[1]
def ssh(c,t=60): return subprocess.run(["ssh","-o","StrictHostKeyChecking=no","-o","ConnectTimeout=10","-p","2222","root@192.168.1.183",c],capture_output=True,text=True,timeout=t)
ssh("for p in $(ps | grep 'build/bin/llama-serve[r]' | awk '{print $1}'); do kill -9 $p; done; sleep 2; cd /src/github.com/netoneko/llama.cpp && (nohup sh bench/serve-q.sh "+q+" > /tmp/serve-"+q+".log 2>&1 &); echo ok")
for i in range(60):
    r=subprocess.run(["curl","-s","-m","3","http://192.168.1.183:8080/health"],capture_output=True,text=True)
    if '"ok"' in r.stdout: print(q,"server up"); break
    time.sleep(3)
print(ssh("ps | grep llama-serve[r]").stdout)
PY
  TBENCH_MAX_REQUESTS=20 TBENCH_TOOL_MAX_CHARS=5000 python3 run.py quant-$q-$(date +%H%M) ../wt-gym-lfm3/experiments/tasks . http://192.168.1.183:8080 system-bg12000 2
done
echo QUANT-DONE
