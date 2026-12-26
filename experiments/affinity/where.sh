#!/bin/sh
# where.sh LAUNCHER...: llama-server (-C 3c --cpu-strict 1, 4 threads) on port 8091; during a 512-token completion
# prints each thread's tid, name, last CPU (stat field 39) and utime, five times.
M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
"$@" -m $M -t 4 -tb 4 -c 4096 -np 1 --host 127.0.0.1 --port 8091 --no-webui -C 3c --cpu-strict 1 > /tmp/where.log 2>&1 &
P=$!
for i in $(seq 1 120); do sleep 1; wget -qO- http://127.0.0.1:8091/health 2>/dev/null | grep -q ok && break; done
S=$(pidof llama-server | tr ' ' '\n' | grep -v "^$(pidof -s llama-server)$" ; pidof llama-server)
for s in $(pidof llama-server); do grep -q 8091 /proc/$s/cmdline 2>/dev/null && SP=$s; done
echo "server pid $SP"; ls /proc/$SP/task | wc -l
B='{"prompt":"Write a long story.","n_predict":512,"temperature":0,"ignore_eos":true,"cache_prompt":false}'
wget -qO- --header 'Content-Type: application/json' --post-data "$B" http://127.0.0.1:8091/completion | tr ',' '\n' | grep predicted_per_second &
sleep 4
for k in 1 2 3; do
  for t in /proc/$SP/task/*; do
    st=$(cat $t/stat 2>/dev/null) || continue
    rest=${st##*) }
    set -- $rest
    # after "comm) ": field 3 is state; field 14 utime; field 39 processor
    shift 11; ut=$1; shift 25; cpu=$1
    printf "%s:%s:cpu%s:u%s  " "$(basename $t)" "$(tr -d '\n' < $t/comm)" "$cpu" "$ut"
  done; echo; sleep 1
done
wait %2 2>/dev/null; sleep 8
kill $P
