# CPU llama-bench on Akuma, the serve-q.sh settings: prefill 11 free threads, decode 6 pinned (-C 3f --cpu-strict 1).
B=/root/build-noomp/bin; D=/src/github.com/netoneko/gym-lfm3/runs/models; O=/root/cpu-q40; mkdir -p $O
{ date; uname -a; cat /proc/power 2>/dev/null | head -5; } > $O/env.txt
for q in Q4_K_M Q4_0-requant QAD-Q4_0; do
  M=$D/LFM3-1.7B-$q.gguf
  sha256sum $M >> $O/env.txt
  LD_LIBRARY_PATH=$B $B/llama-bench -m $M -t 11 -p 512 -n 0 -r 3 -o md > $O/$q-pp.md 2> $O/$q-pp.err
  LD_LIBRARY_PATH=$B $B/llama-bench -m $M -t 6 -C 3f --cpu-strict 1 -p 0 -n 128 -r 3 -o md > $O/$q-tg.md 2> $O/$q-tg.err
done
date >> $O/env.txt; echo done > $O/DONE
