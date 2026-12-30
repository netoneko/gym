#!/bin/bash
set -euo pipefail
directory=${1:?replay directory required}
blocks=${2:-15,19,23,31}
sage=${ATLAS_SAGE_BIN:?set ATLAS_SAGE_BIN}
model=${GYM_RUN_MODEL:?set GYM_RUN_MODEL}
[[ ! -e "$directory/sage-stats.jsonl" && ! -e "$directory/states.f32" ]]
points=$(wc -l < "$directory/replay-input.jsonl")
IFS=, read -r -a layers <<< "$blocks"
# Every replay segment writes at most prompt, thinking, and end states.
maximum=$((points * 3 * ${#layers[@]} * 4096 * 4))
used=$(du -s -B1 "$(dirname "$directory")" | cut -f1)
test "$((used + 2 * maximum))" -lt 10000000000
nice -n 10 "$sage" "$model" --turns --ctx 12288 --threads 8 --batch 2048 --ubatch 512 \
    --flash-attn on --gpu-layers 99 --blocks "$blocks" --think-end 248069 \
    --raw-states "$directory/states.f32" < "$directory/replay-input.jsonl" \
    > "$directory/sage-stats.jsonl" 2> "$directory/sage.log"
if rg -in 'failed to decode|failed to process|decode (failed|error)|error (in|during) decode|llama_decode:.*(error|failed)' "$directory/sage.log"; then
    exit 1
fi
test "$(wc -l < "$directory/replay-input.jsonl")" -eq "$(wc -l < "$directory/sage-stats.jsonl")"
nice -n 10 zstd -q -T2 -1 "$directory/states.f32" -o "$directory/states.f32.zst"
(
    cd "$directory"
    sha256sum replay-input.jsonl replay-index.jsonl sage-stats.jsonl states.f32 states.f32.zst > capture.sha256
)
printf '{"dtype":"float32 little-endian","block_order":[%s],"width":4096,"point_order":["prompt","thinking","end"]}\n' \
    "$blocks" > "$directory/state-layout.json"
printf '{"checkpoints":%d,"raw_bytes":%d}\n' \
    "$(wc -l < "$directory/sage-stats.jsonl")" "$(wc -c < "$directory/states.f32")"
