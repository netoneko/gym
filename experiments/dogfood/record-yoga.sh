#!/bin/sh
# record.sh DIR: the layers of the tries in DIR/NN.rows, a place at a time; waits until the chip is below 65 C before each. One that is done is not done again.
cd /root/gym-b2/trace; export LD_LIBRARY_PATH=/root/socrates/lib:/opt/llama-hip/variants/q2p:/opt/llama-hip:/opt/hip/lib; echo smu=p:1b:960 > /dev/power
cool() { n=0; while [ $n -lt 60 ]; do t=$(sed -n 's/^smu_thermal=soc_c:\([0-9]*\).*/\1/p' /proc/power); [ -n "$t" ] && [ "$t" -lt 65 ] && break; sleep 3; n=$((n+1)); done; }
for r in $1/*.rows; do b=${r%.rows}; [ -e $b.index ] && continue; cool; rm -f $b.f32
  ./sage-profile /src/github.com/netoneko/gym-lfm3/runs/models/Ternary-Bonsai-2-9B-Q2_0.gguf --ctx 12288 --gpu-layers 99 --threads 6 --no-mmap --odds --taps l_out --layers 2,8,14,20,26 --raw $b.f32 --max-mib 2048 < $r > $b.part 2> last.err && mv $b.part $b.index && echo "$(date +%T) $b" || { echo "BROKEN $b"; exit 1; }
done; echo DONE
