# serve.sh CONTEXT [OPTION..]: on the yoga under Akuma: stops the server it started before, starts Bonsai on the GPU with that window, waits until it is ready
cd "$(dirname "$0")"; [ -f serve.pid ] && kill "$(cat serve.pid)" 2>/dev/null; c=$1; shift
export LD_LIBRARY_PATH=/opt/llama-hip/variants/q2p:/opt/llama-hip:/opt/hip/lib
n=0; while curl -s -m 2 localhost:8080/health >/dev/null; do sleep 0.3; n=$((n+1)); [ $n -gt 60 ] && { echo "something else holds the port"; exit 1; }; done
echo smu=p:1b:960 > /dev/power
nohup /opt/llama-hip/llama-server -m /src/github.com/netoneko/gym-lfm3/runs/models/Ternary-Bonsai-2-9B-Q2_0.gguf -ngl 99 -t 6 --load-mode none -c $c -np 1 -cram 0 -ctxcp 2 -fa on --jinja --no-context-shift --host 0.0.0.0 --port 8080 --alias local --no-webui "$@" > serve-$c.log 2>&1 < /dev/null & echo $! > serve.pid
n=0; while ! curl -s -m 2 localhost:8080/health | grep -q '"ok"'; do sleep 0.3; n=$((n+1)); [ $n -gt 200 ] && { echo "not ready"; exit 1; }; done; echo "ready $c"
