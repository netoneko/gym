#!/bin/sh
# One review of oof-rs-nostd (d8a371e): run.sh ROOT OUT POLICY CONTEXT SEED     ROOT: Alpine with git, rust, python3-requests and the built program (docs/compaction-study.md)
# CONTEXT 4096 or 12288: compaction starts at about 73 % of it, as in the errands. The box has no network, one socket leads to the model (GYM_HOST:8080).
here=$(cd "$(dirname "$0")" && pwd); root=$1; policy=$3; context=$4; name=$3-$4-$5; d=$2/$name
[ -e "$d/end" ] && exit 0
case $context in 4096) at=3000 list=2500 ;; 12288) at=9000 list=7500 ;; none) at=0 list=0 ;; *) exit 2 ;; esac
rm -rf "$d"; mkdir -p "$d/box" "$d/agent"; cp -a "$root/." "$d/box/"
# the repository names a target Alpine's Rust does not have; meow does not pass the environment on, so cargo itself says it
printf '#!/bin/sh\nCARGO_BUILD_TARGET=x86_64-alpine-linux-musl exec /usr/bin/cargo.real "$@"\n' > "$d/cargo"; mv "$d/box/usr/bin/cargo" "$d/box/usr/bin/cargo.real"; mv "$d/cargo" "$d/box/usr/bin/cargo"; chmod 755 "$d/box/usr/bin/cargo"
for f in ../../tbench/meow.py ../../tbench/automaton.py ../../tbench/pyimports.py ../../oofbox/agent/system.txt ../../oofbox/agent/prove.txt policy.py ../dask/bridge.py; do cp "$here/$f" "$d/agent/"; done
python3 "$here/../dask/bridge.py" out "$d/agent/door" 8080 "${GYM_HOST:-192.168.1.183}" & door=$!
start=$(date +%s)
timeout -k 5 $((${LIMIT:-900} + 30)) nice -n 10 bwrap --bind "$d/box" / --bind "$d/agent" /agent --dev /dev --proc /proc --tmpfs /tmp --unshare-all --uid 0 --gid 0 --die-with-parent --chdir /work --clearenv \
  --setenv PATH /usr/sbin:/usr/bin:/sbin:/bin --setenv HOME /root --setenv POLICY "$policy" --setenv LIST_CHARS $list --setenv OPENAI_API_KEY none --setenv OPENAI_HOST http://127.0.0.1:8080 \
  --setenv OPENAI_BASE_PATH v1/chat/completions --setenv OPENAI_MODEL local --setenv MEOW_SYSTEM /agent/system.txt --setenv MEOW_LOG /agent/turns.jsonl --setenv MEOW_MAX_REQUESTS 80 --setenv MEOW_THINK any:256 --setenv MEOW_TOOL_TIMEOUT 60 \
  --setenv MEOW_TOOL_MAX_CHARS 4000 --setenv MEOW_COMPACT_AT $at --setenv MEOW_SYNTAX_RETRIES 80 \
  sh -c "python3 /agent/bridge.py in /agent/door 8080 & sleep 1; timeout ${LIMIT:-900} python3 -u /agent/policy.py < /agent/prove.txt; echo ended \$?" > "$d/text.txt" 2>&1
seconds=$(($(date +%s) - start)); kill $door
cp "$d/box/work/report.md" "$d/report.md" 2>/dev/null; mv "$d/agent/turns.jsonl" "$d/turns.jsonl"; (cd "$d/box/work/oof-rs-nostd" && git diff --stat) > "$d/changed.txt" 2>&1
rm -rf "$d/box" "$d/agent"
python3 -I - "$d" "$name" $seconds <<'P'
import json, sys
R = [json.loads(l) for l in open(sys.argv[1] + '/turns.jsonl')]
T = [r['response']['usage'] for r in R if r['kind'] == 'turn' and r['response'].get('usage')]
C = [r for r in R if r['kind'] == 'compact']
try: words = len(open(sys.argv[1] + '/report.md').read().split())
except OSError: words = None
end = dict(name=sys.argv[2], seconds=int(sys.argv[3]), requests=len(T), compactions=len(C), compact_seconds=round(sum(r['latency_s'] for r in C)), prompts=[t['prompt_tokens'] for t in T], report_words=words)
json.dump(end, open(sys.argv[1] + '/end', 'w')); print(json.dumps({**end, 'prompts': [max(end['prompts'], default=0)]}))
P
