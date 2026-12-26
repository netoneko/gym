# CPU bench with powersave stopped and policy=max's reversible knobs by hand: fclk_max=2000,
# deadline_bsp=0, idlesleep=0, netpark/pumppark 10 ms. CPPC (epp/cppc_max) left alone: it cannot be turned off.
herd stop powersave
sleep 2
for kv in fclk_max=2000 deadline_bsp=0 idlesleep=0 netpark_ms=10 pumppark_ms=10; do echo $kv > /dev/power; done
sleep 2
B=/root/build-noomp/bin; D=/src/github.com/netoneko/gym-lfm3/runs/models; O=/root/cpu-q40-fclk; mkdir -p $O
echo smu_metrics=1 > /dev/power
{ date; uname -a; grep -E "^(fclk_max|deadline_bsp|idlesleep|cppc=|epp|smu_metrics)" /proc/power; } > $O/env.txt
for q in Q4_K_M Q4_0-requant QAD-Q4_0; do
  M=$D/LFM3-1.7B-$q.gguf
  LD_LIBRARY_PATH=$B $B/llama-bench -m $M -t 11 -p 512 -n 0 -r 3 -o md > $O/$q-pp.md 2> $O/$q-pp.err
  LD_LIBRARY_PATH=$B $B/llama-bench -m $M -t 6 -C 3f --cpu-strict 1 -p 0 -n 128 -r 3 -o md > $O/$q-tg.md 2> $O/$q-tg.err
done
echo smu_metrics=1 > /dev/power; grep -E "^(fclk_max|smu_metrics|smu_thermal)" /proc/power >> $O/env.txt
herd start powersave
date >> $O/env.txt; echo done > $O/DONE
