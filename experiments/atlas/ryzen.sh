#!/bin/bash
set -euo pipefail
phase=${1:?phase required}
directory=${2:?run directory required}
shift 2
server=${ATLAS_SERVER_BIN:?set ATLAS_SERVER_BIN}
model=${GYM_RUN_MODEL:?set GYM_RUN_MODEL}
mkdir -p "$directory"
[[ ! -e "$directory/server.log" ]]
"$server" --list-devices > "$directory/devices.log" 2>&1
rg -qi "Vulkan0:.*Radeon 780M" "$directory/devices.log"
nice -n 10 "$server" -m "$model" --device Vulkan0 -ngl 99 -lv 4 -c 12288 -np 1 -cram 0 -fa on --jinja \
    --no-context-shift --min-p 0 --temp 0.7 --top-p 0.8 --top-k 20 --host 127.0.0.1 \
    --port 18579 --alias lfm3 --no-webui --offline --reasoning-budget 256 \
    > "$directory/server.log" 2>&1 &
server_pid=$!
cleanup() {
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
for ((attempt=0; attempt<120; attempt++)); do
    kill -0 "$server_pid"
    if curl --noproxy '*' -fsS http://127.0.0.1:18579/health > /dev/null 2>&1; then
        break
    fi
    sleep 1
done
# A CPU fallback would invalidate timing and the agreed Ryzen run.
nice -n 10 python3 experiments/atlas/run.py "$phase" "$directory" "$@"
if rg -in 'failed to decode|failed to process|decode (failed|error)|error (in|during) decode|llama_decode:.*(error|failed)' "$directory/server.log"; then
    exit 1
fi
