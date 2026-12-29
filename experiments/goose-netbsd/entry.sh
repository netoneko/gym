#!/bin/bash
set -euo pipefail
arm=$1
export HOME=/tmp/goose-home GOOSE_DISABLE_KEYRING=1 GOOSE_MODE=auto
export OPENAI_BASE_PATH=v1/chat/completions
export GOOSE_TELEMETRY_ENABLED=false GOOSE_DISABLE_SESSION_NAMING=true GOOSE_DISABLE_TOOL_CALL_SUMMARY=true
umask 077
mkdir -p "$HOME/.config/goose"
printf 'OPENAI_API_KEY: none\n' > "$HOME/.config/goose/secrets.yaml"
exec goose run --provider openai --model "${GOOSE_MODEL:?}" --no-profile --no-session \
    --with-extension "gym:python3 /opt/benchmark/tools.py $arm" \
    --max-turns 4294967295 --max-tool-repetitions 4294967295 --stats --output-format stream-json \
    --system "$(cat /opt/benchmark/system.txt)" --instructions /opt/benchmark/instruction.md
