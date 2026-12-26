#!/bin/bash
# The 16 tbench tasks, two passes, per model on the workstation's 780M (Vulkan llama-server, two 16k slots,
# two-slot background compaction at 12k). SERVER_EXTRA adds server flags, TAG suffixes the run name. Each server's PID is recorded and killed by PID.
cd /tmp/claude-1001/s/557341086524/scratchpad/tbench
echo $$ > ws-models-run.pid
B=/tmp/claude-1001/s/557341086524/scratchpad/llama-ws-vulkan/bin/llama-server
M=/tmp/claude-1001/s/557341086524/scratchpad/wt-gym-lfm3/runs/models
P=18431
for m in "$@"; do
  $B -m $M/$m.gguf -ngl 99 -c 32768 -np 2 -fa on --jinja --host 127.0.0.1 --port $P --alias lfm3 --no-webui $SERVER_EXTRA > ws-server-$m$TAG.log 2>&1 &
  SP=$!; echo $SP > ws-server.pid
  for i in $(seq 120); do curl -s -m 2 localhost:$P/health | grep -q '"ok"' && break; sleep 1; done
  echo "== $m server $SP up"
  TBENCH_MAX_REQUESTS=20 TBENCH_TOOL_MAX_CHARS=5000 python3 run.py ws780-$m$TAG-$(date +%H%M) ../wt-gym-lfm3/experiments/tasks . http://127.0.0.1:$P system-bg12000 ${REPS:-2}
  kill $SP; sleep 2; kill -9 $SP 2>/dev/null
done
echo WS-DONE
