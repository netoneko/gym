cd /root/hrx/llama-hrx; export LD_LIBRARY_PATH=$PWD
M=/mnt/p5/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
GGML_SCHED_DEBUG=2 timeout 300 ./llama-completion -v -m $M -dev HRX0 -ngl 99 -t 4 --temp 0 -n 4 -no-cnv -fa off -p hi > /dev/null 2> /tmp/sched.err < /dev/null
echo "lines $(wc -l < /tmp/sched.err)"
echo "splits per graph print:"; grep "## SPLIT" /tmp/sched.err | awk '{print $4}' | sort | uniq -c
echo "first SPLIT line:"; grep -m1 "## SPLIT" /tmp/sched.err
echo "ops in CPU splits (all graph prints):"
awk '/## SPLIT/{b=$4} /node #/{ if (b ~ /CPU/) { for(i=1;i<=NF;i++) if ($i ~ /^\(/) { gsub(/[(),]/,"",$i); print $i; break } } }' /tmp/sched.err | sort | uniq -c | sort -rn | head -15
grep -m3 "node #" /tmp/sched.err
