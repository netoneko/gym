#!/bin/bash
# Build a fresh image containing only the runner, Goose, and the task prompt.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
context=$(mktemp -d)
trap 'rm -rf -- "$context"' EXIT
cp "$here"/{Dockerfile,tools.py,entry.sh,system.txt} "$context/"
cp "${GOOSE_BIN:-$(command -v goose)}" "$context/goose"
cp "$repo/evidence/lfm3/tbench-meow/tasks/netbsd/instruction.md" "$context/"
box build -t gym:goose-netbsd "$context"
