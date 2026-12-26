#!/bin/bash
# Queued after ws-more-run: Ministral-3-3B-Reasoning (download + sha), then Qwen3.5-2B with thinking off.
cd /tmp/claude-1001/s/557341086524/scratchpad/tbench
echo $$ > ws-next.pid
( cd /tmp/claude-1001/s/557341086524/scratchpad/wt-gym-lfm3/runs/models && curl -fsL --retry 3 -o Ministral-3-3B-Reasoning-2512-Q4_K_M.gguf "https://huggingface.co/mistralai/Ministral-3-3B-Reasoning-2512-GGUF/resolve/b432f0a2c144af8a1937b06e2ea7f75ebb4d0b31/Ministral-3-3B-Reasoning-2512-Q4_K_M.gguf" && OID=$(curl -s -m 20 "https://huggingface.co/api/models/mistralai/Ministral-3-3B-Reasoning-2512-GGUF/tree/b432f0a2c144af8a1937b06e2ea7f75ebb4d0b31" | python3 -c "
import json,sys
for f in json.load(sys.stdin):
    if f['path']=='Ministral-3-3B-Reasoning-2512-Q4_K_M.gguf': print(f['lfs']['oid'])") && echo "$OID  Ministral-3-3B-Reasoning-2512-Q4_K_M.gguf" | sha256sum -c ) > ministral-r-dl.status 2>&1
while ! grep -q MORE-DONE ws-more-run.log 2>/dev/null; do sleep 15; done
grep -q ': OK' ministral-r-dl.status && ./ws-models-run.sh Ministral-3-3B-Reasoning-2512-Q4_K_M
TAG=-nothink SERVER_EXTRA="--reasoning-budget 0" ./ws-models-run.sh Qwen3.5-2B-Q4_K_M
echo NEXT-DONE
