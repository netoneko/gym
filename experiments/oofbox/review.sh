# review.sh MODEL ARM RUN [THINK]: one review on the yoga's Akuma. MODEL only names the output (serve-gpu.sh has loaded it), ARM is
# read or prove (TAG is added to the name, IMAGE is the box), THINK a limit such as any:256. Every run is a new container. Leaves out/MODEL-ARM-RUN.{report.md,jsonl,txt}.
O=/root/oofbox/out; mkdir -p $O; N=$1-$2${TAG:-}-$3; T0=$(date +%s)
timeout ${LIMIT:-900} box run --rm -e OPENAI_HOST=http://127.0.0.1:8080 -e OPENAI_BASE_PATH=v1/chat/completions -e OPENAI_MODEL=lfm3 \
    -e OPENAI_API_KEY=none -e MEOW_LOG=/tmp/log.jsonl -e MEOW_SYSTEM=/opt/agent/system.txt -e MEOW_COMPACT_MODE=bg -e MEOW_COMPACT_AT=${COMPACT:-12000} \
    -e MEOW_MAX_REQUESTS=${REQ:-40} -e MEOW_TOOL_TIMEOUT=60 -e MEOW_TOOL_MAX_CHARS=5000 -e MEOW_THINK=$4 ${IMAGE:-oofbox:agent} \
    sh -c "timeout ${INNER:-780} python3 /opt/agent/meow.py < /opt/agent/$2.txt > /tmp/t.txt 2>&1; echo \"exit \$?\" >> /tmp/t.txt
           cd /work/oof-rs-nostd; git status --short >> /tmp/t.txt; echo ==REPORT; cat /work/report.md; echo; echo ==LOG; cat /tmp/log.jsonl; echo ==TEXT; cat /tmp/t.txt" > $O/$N.all 2>$O/$N.err
awk -v b=$O/$N '/^==REPORT$/{f=b".report.md";next} /^==LOG$/{f=b".jsonl";next} /^==TEXT$/{f=b".txt";next} f{print > f}' $O/$N.all
echo "$N $(($(date +%s) - T0)) s, $(grep -c . $O/$N.jsonl) requests, $(wc -w < $O/$N.report.md) words, $(grep ^exit $O/$N.txt | tail -1)"
