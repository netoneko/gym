#!/bin/bash
set -euo pipefail
case "${1:-}" in
    bash|webfetch|tasks) arm=$1 ;;
    *) echo "Usage: bash experiments/goose-netbsd/run.sh bash|webfetch|tasks" >&2; exit 2 ;;
esac
exec timeout -k 5 600 box run --rm --entrypoint /bin/bash \
    -e "OPENAI_HOST=${OPENAI_HOST:-http://127.0.0.1:8080}" \
    -e "GOOSE_MODEL=${GOOSE_MODEL:-lfm3}" \
    gym:goose-netbsd /opt/benchmark/entry.sh "$arm"
