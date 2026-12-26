#!/bin/bash
# Ministral-3-3B-Reasoning with Mistral's thinking section ahead of our system prompt (its template only adds it when no system prompt is given).
cd /tmp/claude-1001/s/557341086524/scratchpad/tbench
TBENCH_SYSTEM_NAME=system-think.txt TAG=-think ./ws-models-run.sh Ministral-3-3B-Reasoning-2512-Q4_K_M
echo MR-DONE
