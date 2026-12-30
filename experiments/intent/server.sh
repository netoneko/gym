#!/bin/bash
# server.sh LOG COMMAND...: the stock server on ryzen's GPU for as long as COMMAND runs. Needs SERVER_BIN and MODEL.
log=${1:?log}; shift
nice "${SERVER_BIN:?}" -m "${MODEL:?}" --device Vulkan0 -ngl 99 -c 12288 -np 1 -cram 0 -fa on --jinja --no-context-shift --host 127.0.0.1 --port 18579 --alias lfm3 --no-webui --offline --reasoning-budget 256 > "$log" 2>&1 & pid=$!
trap 'kill $pid; wait $pid 2>/dev/null' EXIT
for _ in $(seq 90); do curl -fs -m 2 http://127.0.0.1:18579/health > /dev/null && break; kill -0 $pid || exit 1; sleep 1; done
"$@"
