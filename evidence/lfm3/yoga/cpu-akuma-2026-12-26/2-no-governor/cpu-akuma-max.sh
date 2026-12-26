# Same CPU bench as cpu-akuma.sh, under powersaved policy=max (the gym's earlier Akuma conditions).
herd stop powersave
sleep 2
/bin/powersaved policy=max > /root/powersaved-max.log 2>&1 &
PS=$!
sleep 5
echo smu_metrics=1 > /dev/power; grep -E "^(fclk_max|epp|cppc=|smu_metrics)" /proc/power > /root/cpu-q40-max-power.txt
B=/root/build-noomp/bin; D=/src/github.com/netoneko/gym-lfm3/runs/models; O=/root/cpu-q40-max; mkdir -p $O
{ date; uname -a; cat /root/cpu-q40-max-power.txt; } > $O/env.txt
for q in Q4_K_M Q4_0-requant QAD-Q4_0; do
  M=$D/LFM3-1.7B-$q.gguf
  LD_LIBRARY_PATH=$B $B/llama-bench -m $M -t 11 -p 512 -n 0 -r 3 -o md > $O/$q-pp.md 2> $O/$q-pp.err
  LD_LIBRARY_PATH=$B $B/llama-bench -m $M -t 6 -C 3f --cpu-strict 1 -p 0 -n 128 -r 3 -o md > $O/$q-tg.md 2> $O/$q-tg.err
done
echo smu_metrics=1 > /dev/power; grep -E "^(fclk_max|epp|smu_metrics|smu_thermal)" /proc/power >> $O/env.txt
kill $PS
sleep 1
herd start powersave
date >> $O/env.txt; echo done > $O/DONE
