#!/bin/bash
set -euo pipefail
directory=${1:?capture directory required}
binary=${ATLAS_PRISM_POINTS:?set ATLAS_PRISM_POINTS}
model=${GYM_RUN_MODEL:?set GYM_RUN_MODEL}
[[ ! -e "$directory/capture.bin" ]]
export CAPTURE_CTX=12288
export CAPTURE_SITES=l_out-15,l_out-19,l_out-23,l_out-31,attn_output-15,linear_attn_out-20,ffn_out-20
nice -n 10 "$binary" "$model" points 248058,248046 \
    < "$directory/input.bin" > "$directory/capture.bin" 2> "$directory/capture.log"
if rg -in 'failed to decode|failed to process|decode (failed|error)|error (in|during) decode' "$directory/capture.log"; then
    exit 1
fi
printf '{"bytes":%d}\n' "$(wc -c < "$directory/capture.bin")"
