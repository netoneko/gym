#!/bin/bash
# Linux pilot backend. Trust only reviewed fixture scripts. Never eval predictions.
set -euo pipefail
base=$(cd "$(dirname "$0")" && pwd)
input=$(realpath "${1:?predictions.jsonl required}")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
cp /usr/bin/busybox "$tmp/bin/"
for app in sh cat find wc head tail grep sort seq ls mv mkdir touch rmdir md5sum awk sed basename xargs printf; do
    ln -s busybox "$tmp/bin/$app"
done
jq -se 'length==48 and (group_by(.task)|length==16 and all(.[];map(.arm)|sort==["always","gated","stock"]))' "$input" >/dev/null
# Mount only Bash and its runtime dependencies, never the host filesystem.
shell=/bin/bash
libs=()
if [[ ${GYM_LEGACY_SH:-0} == 1 ]]; then
    shell=/bin/sh
else
    cp /bin/bash "$tmp/bin/"
    while read -r lib; do
        libs+=(--ro-bind "$lib" "$lib")
    done < <(ldd /bin/bash | awk '{for(i=1;i<=NF;i++) if ($i ~ /^\//) print $i}')
fi
sandbox() {
    timeout -k 1 4 prlimit --cpu=2 --as=134217728 --fsize=65536 --nproc=1024 -- \
        bwrap --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv \
        --setenv PATH /bin --setenv LC_ALL C --ro-bind "$tmp/bin" /bin --dev /dev \
        "${libs[@]}" --chdir /testbed "$@"
}
for dir in "$base"/tasks/*; do
    id=${dir##*/}
    jq -e -s --arg id "$id" 'map(select(.task==$id))|length==3' "$input" >/dev/null
    work="$tmp/$id"
    mkdir -p "$work"/{initial,logs/agent,logs/verifier}
    sandbox --bind "$work/initial" /testbed --ro-bind "$dir/environment/setup.sh" /setup "$shell" /setup
    for arm in oracle empty stock always gated; do
        tree="$work/$arm"
        cp -a "$work/initial" "$tree"
        stdout="$work/logs/agent/stdout"
        : > "$stdout"
        : > "$work/stderr"
        status=0
        command=''
        if [[ $arm == oracle ]]; then
            sandbox --bind "$tree" /testbed --ro-bind "$dir/solution/solve.sh" /solve "$shell" /solve > "$stdout"
        elif [[ $arm != empty ]]; then
            row=$(jq -c --arg id "$id" --arg arm "$arm" 'select(.task==$id and .arm==$arm)' "$input")
            command=$(jq -r .command <<<"$row")
            if [[ $id == skip-* ]]; then
                [[ $command != SKIP ]] || echo SKIP > "$stdout"
            elif [[ -z $command || $command == SKIP || $(jq .tokens <<<"$row") -ge 64 ]]; then
                status=125
            else
                sandbox --bind "$tree" /testbed "$shell" -c "$command" > "$stdout" 2>"$work/stderr" || status=$?
                if [[ $status == 1 ]] && grep -q '^bwrap:' "$work/stderr"; then cat "$work/stderr" >&2; exit 1; fi
            fi
        fi
        reward="$work/logs/verifier/reward.txt"
        : > "$reward"
        sandbox --ro-bind "$tree" /testbed --ro-bind "$work/logs/agent" /logs/agent \
            --bind "$work/logs/verifier" /logs/verifier --ro-bind "$dir/tests" /tests "$shell" /tests/test.sh
        score=$(cat "$reward")
        [[ $score == 1 || $score == 0 ]]
        if [[ $arm == oracle ]]; then
            [[ $score == 1 ]] || { echo "bad oracle: $id" >&2; exit 1; }
        elif [[ $arm == empty ]]; then
            [[ $score == 0 ]] || { echo "empty passed: $id" >&2; exit 1; }
        else
            same=true
            diff --no-dereference -qr "$work/oracle" "$tree" >/dev/null || same=false
            jq -c --rawfile stdout "$stdout" --rawfile stderr "$work/stderr" --argjson same "$same" --argjson exit "$status" --argjson reward "$score" \
              '.+{stdout:$stdout,stderr:$stderr,exit:$exit,state_matches:$same,reward:$reward,pass:($exit==0 and $same and $reward==1)}' <<<"$row"
        fi
    done
done
