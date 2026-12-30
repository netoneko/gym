#!/bin/sh
# One errand in a throwaway Alpine: run.sh ROOT REQUEST.txt OUT N    (ROOT: an unpacked Alpine with bash, python3, py3-requests and curl)
# OUT/N.jsonl holds every request, OUT/N.txt the transcript. MEOW_TOOLS, MEOW_THINK, MEOW_CATCH and GYM_SERVER can be set.
# SETTINGS=settings/plain.env takes all of them from that file, and only runs while the agent, its prompt and the file match settings/frozen.sha256.
set -e
here=$(cd "$(dirname "$0")" && pwd); root=$1; request=$2; out=$3; n=$4
mkdir -p "$out/box-$n"; cp -a "$root/." "$out/box-$n/"; mkdir -p "$out/box-$n/testbed" "$out/box-$n/agent" "$out/box-$n/log"
cp "$here/../tbench/meow.py" "$here/../tbench/automaton.py" "$here/../tbench/pyimports.py" "$here/system.txt" "$out/box-$n/agent/"
if [ -n "$SETTINGS" ]; then
  (cd "$here/.." && sha256sum --quiet -c errands/settings/frozen.sha256) || { echo "the frozen setup changed"; exit 3; }
  unset MEOW_SYNTAX_RETRIES MEOW_ASKS; set -a; . "$SETTINGS"; set +a
fi
start=$(date +%s)
timeout -k 5 "${ERRAND_SECONDS:-900}" bwrap --bind "$out/box-$n" / --dev /dev --proc /proc --tmpfs /tmp --unshare-all --share-net --uid 0 --gid 0 --die-with-parent --chdir /testbed --clearenv \
  --setenv PATH /usr/sbin:/usr/bin:/sbin:/bin --setenv HOME /root --setenv OPENAI_API_KEY none --setenv OPENAI_HOST "${GYM_SERVER:-http://192.168.1.183:8080}" --setenv OPENAI_BASE_PATH v1/chat/completions \
  --setenv OPENAI_MODEL local --setenv MEOW_TOOLS "${MEOW_TOOLS:-bash+python+write+tasks}" --setenv MEOW_SYSTEM /agent/system.txt --setenv MEOW_LOG /log/turns.jsonl --setenv MEOW_MAX_REQUESTS "${MEOW_MAX_REQUESTS:-60}" \
  --setenv MEOW_THINK "${MEOW_THINK:-any:256}" --setenv MEOW_TOOL_TIMEOUT "${MEOW_TOOL_TIMEOUT:-60}" --setenv MEOW_TOOL_MAX_CHARS "${MEOW_TOOL_MAX_CHARS:-4000}" --setenv MEOW_COMPACT_AT "${MEOW_COMPACT_AT:-9000}" --setenv MEOW_CATCH "${MEOW_CATCH:-}" --setenv MEOW_PY_IMPORTS "${MEOW_PY_IMPORTS:-1}" --setenv MEOW_TOOL_SYNTAX "${MEOW_TOOL_SYNTAX-check}" --setenv MEOW_SYNTAX_RETRIES "${MEOW_SYNTAX_RETRIES:-5}" --setenv MEOW_ASKS "${MEOW_ASKS:-3}" \
  python3 -u /agent/meow.py < "$request" > "$out/$n.txt" 2>&1 || echo "ended with status $?" >> "$out/$n.txt"
echo "seconds $(( $(date +%s) - start ))" >> "$out/$n.txt"
cp "$out/box-$n/log/turns.jsonl" "$out/$n.jsonl"
