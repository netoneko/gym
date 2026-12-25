#!/bin/bash
# Log each invocation, including failures. Run from the repo root.
set -euo pipefail
label=${1:?usage: record.sh LABEL gym-subcommand ...}
shift
[[ $label =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
gym=${GYM_BIN:-target/release/gym}
mkdir -p docs/runs runs
run=$(date -u +%Y%m%dT%H%M%SZ)-"$label"-$$
out=runs/$run
note=docs/runs/$run.md
mkdir "$out"
test ! -e "$note"
start=$(date +%s)
{
    echo "# $label"
    echo
    echo "Started $(date -u +%FT%TZ) on $(uname -srm)."
    echo
    echo '~~~'
    printf '%q' "$gym"
    printf ' %q' "$@"
    echo
    git rev-parse HEAD
    sha256sum "$gym"
    echo "CPU plugin ${GYM_CPU_BACKEND:-default}"
    if [[ -n ${GYM_RUN_MODEL:-} ]]; then
        sha256sum "$GYM_RUN_MODEL"
        echo "llama.cpp ${GYM_LLAMA_REV:-unspecified}; Cera ${GYM_CERA_REV:-unspecified}"
        if [[ -n ${GYM_CERA_BIN:-} ]]; then sha256sum "$GYM_CERA_BIN"; fi
    fi
    echo '~~~'
    echo
    if [[ -n ${GYM_RUN_SUMMARY:-} ]]; then
        printf '[Protocol and results](%s).\n' "$GYM_RUN_SUMMARY"
    fi
} > "$note"
finish() {
    rc=$?
    trap - EXIT
    printf '\nExit %s after %s wall seconds. Output in `%s`.\n' "$rc" "$(( $(date +%s) - start ))" "$out" >> "$note"
    if [[ -f $out/data.jsonl ]]; then
        printf '\n%s output rows.\n' "$(wc -l < "$out/data.jsonl")" >> "$note"
        sha256sum "$out/data.jsonl" >> "$note"
    fi
    echo "$out" >&2
    exit "$rc"
}
trap finish EXIT
"$gym" "$@" > "$out/data.jsonl" 2> "$out/stderr.log"
if [[ ${GYM_CHECK_DECODE:-0} == 1 ]] &&
    grep -Ein 'failed to decode|failed to process|decode (failed|error)|error (in|during) decode|llama_decode:.*(error|failed)' "$out/stderr.log" >&2; then
    echo "Decode error in $out/stderr.log" >&2
    exit 1
fi
cat "$out/data.jsonl"
