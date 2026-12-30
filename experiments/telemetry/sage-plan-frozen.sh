#!/bin/bash
# The temporary server is used only for chat templates and tokenization.
set -euo pipefail
server=${1:?llama-server}
model=${2:?GGUF}
logs=${3:?frozen run directory}
input=${4:?output token plan}
labels=${5:?output labels}
port=${6:-19431}
url="http://127.0.0.1:$port/health"
if curl --noproxy '*' --silent --max-time 1 "$url" >/dev/null; then
    echo "local port $port is already serving HTTP" >&2
    exit 1
fi
server_cmd=("$server" --model "$model" --host 127.0.0.1 --port "$port" --gpu-layers 0
            --threads 4 --ctx-size 12288 --parallel 1 --no-warmup --no-ui --fit off)
nice -n 10 "${server_cmd[@]}" > "$input.server.log" 2>&1 &
server_pid=$!
cleanup() {
    if kill -0 "$server_pid" 2>/dev/null; then
        kill "$server_pid"
    fi
    wait "$server_pid" || true
}
trap cleanup EXIT
for _ in {1..60}; do
    if ! kill -0 "$server_pid" 2>/dev/null; then
        echo "local tokenizer exited; see $input.server.log" >&2
        exit 1
    fi
    if curl --noproxy '*' --silent --fail --max-time 1 "$url" >/dev/null; then
        "$(dirname "$0")/sage-plan.py" "$logs" "$input" "$labels" --port "$port"
        exit
    fi
    sleep 1
done
echo "local tokenizer did not become ready; see $input.server.log" >&2
exit 1
