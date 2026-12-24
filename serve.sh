#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1
exec llama-server -m "${MODEL:-q.gguf}" --host 127.0.0.1 --port 8099 -ngl 0 -np 1 -t "${THREADS:-4}" -c 4096 --jinja --reasoning-budget 0 "$@"
