#!/bin/sh
# run.sh HARNESS MODEL REQUEST.txt FILES|- OUT SEED: one job with meow, meow-files (read_file and edit_file as well), vibe or vibe-trim in a fresh Alpine box without any network but the model (proxy.py)
# ROOT: the Alpine root with both; SERVER: where llama-server is. OUT gets: box/ (the folder /testbed as it was left), requests.jsonl, out.txt, row.json
set -e
here=$(cd "$(dirname "$0")" && pwd); h=$1 m=$2 req=$3 files=$4 out=$5 seed=$6; c=vibe.toml t=; [ "$h" = vibe-trim ] && c=vibe-trim.toml t="$here/trim.json"; o=bash+python+write+tasks; [ "$h" = meow-files ] && o=bash+python+write+read+edit+tasks; export TURNS=${TURNS:-50} SECONDS_MAX=${SECONDS_MAX:-600}
mkdir -p "$out/box" "$out/log" "$out/home/.vibe" "$out/agent"; out=$(cd "$out" && pwd); [ "$files" = - ] || cp -a "$files/." "$out/box/"
cp "$here/../tbench/meow.py" "$here/../tbench/automaton.py" "$here/../tbench/pyimports.py" "$here/../tbench/filetools.py" "$here/inbox.sh" "$out/agent/"; cp "$here/${h#vibe*}-system.txt" "$out/agent/system.txt" 2>/dev/null || cp "$here/meow-system.txt" "$out/agent/system.txt"; cp "$here/$c" "$out/home/.vibe/config.toml"; cp "$req" "$out/request.txt"
link=$(mktemp -d /tmp/gymlink.XXXXXX); python3 "$here/proxy.py" "$link/s" "$out/requests.jsonl" "$SERVER" "$(sed "s/SEED/$seed/" "$here/$m.json")" $t & p=$!; trap 'kill $p; rm -rf "$link"' EXIT; while [ ! -S "$link/s" ]; do sleep 0.05; done
start=$(date +%s.%N); set +e
timeout -k 5 $((SECONDS_MAX + 15)) bwrap --ro-bind "$ROOT" / --dev /dev --proc /proc --tmpfs /tmp --bind "$out/box" /testbed --bind "$out/log" /log --bind "$out/home" /root --ro-bind "$out/agent" /agent --ro-bind "$out/request.txt" /request.txt --bind "$link" /link \
  --unshare-all --uid 0 --gid 0 --die-with-parent --chdir /testbed --clearenv --setenv PATH /usr/sbin:/usr/bin:/sbin:/bin --setenv HOME /root --setenv LANG C.UTF-8 --setenv PYTHONDONTWRITEBYTECODE 1 --setenv TURNS "$TURNS" --setenv SECONDS_MAX "$SECONDS_MAX" \
  --setenv OPENAI_API_KEY none --setenv OPENAI_HOST http://127.0.0.1:8080 --setenv OPENAI_BASE_PATH v1/chat/completions --setenv OPENAI_MODEL local --setenv MEOW_TOOLS $o --setenv MEOW_SYSTEM /agent/system.txt --setenv MEOW_LOG /log/turns.jsonl --setenv MEOW_MAX_REQUESTS "$TURNS" \
  --setenv MEOW_TOOL_TIMEOUT 60 --setenv MEOW_TOOL_MAX_CHARS 4000 --setenv MEOW_COMPACT_AT 12288 --setenv MEOW_PY_IMPORTS 0 --setenv MEOW_TOOL_SYNTAX '' --setenv MEOW_SYNTAX_RETRIES 50 --setenv MEOW_ASKS 0 --setenv MEOW_CATCH '' \
  /bin/sh -c 'if [ "${0#meow}" != "$0" ]; then exec timeout -k 5 "$SECONDS_MAX" /agent/inbox.sh meow; else exec /agent/inbox.sh vibe; fi' "$h" > "$out/out.txt" 2> "$out/err.txt"; rc=$?
echo "{\"harness\": \"$h\", \"model\": \"$m\", \"seed\": $seed, \"status\": $rc, \"seconds\": $(echo "$(date +%s.%N) - $start" | bc)}" > "$out/row.json"; cat "$out/row.json"
