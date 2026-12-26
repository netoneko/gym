#!/bin/sh
# srvstats.sh LAUNCHER...: llama-server on 3c / 4 threads, port $PORT, one 256-token completion; prints its timings.
cd "$(dirname "$0")"
M=$1; shift
PORT=${PORT:-8091}
GGML_CPU_THREAD_STATS=1 "$@" -m "$M" -t 4 -tb 4 -c 4096 -np 1 --host 127.0.0.1 --port $PORT --no-webui $EXTRA > /tmp/srvstats.log 2>&1 &
P=$!
for i in $(seq 1 180); do sleep 1; wget -qO- http://127.0.0.1:$PORT/health 2>/dev/null | grep -q ok && break; done
B='{"prompt":"Write a long story about a cat who learns to program kernels.","n_predict":256,"temperature":0,"ignore_eos":true,"cache_prompt":false}'
for r in 1 2; do wget -qO- --header 'Content-Type: application/json' --post-data "$B" http://127.0.0.1:$PORT/completion | tr ',' '\n' | grep -E 'predicted_per_second|predicted_n|"steps|compute|barrier|threads|nodes|migrated|_ms"' | head -40; echo ---; done
kill -9 $P; while kill -0 $P 2>/dev/null; do sleep 0.2; done
