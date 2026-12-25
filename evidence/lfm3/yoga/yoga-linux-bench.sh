export PATH=$PWD/runs/bbin:$PATH
source experiments/akuma-env.sh
export GYM_CERA_BIN=$PWD/runs/gym-cera GYM_BENCH_THREADS="1 4 8 12"
for rep in 1 2; do
  echo "== rep $rep $(date)"; cat /proc/loadavg
  bash experiments/lfm3-bench.sh yoga-linux runs/models/LFM3-1.7B-Q4_K_M.gguf both
  echo "exit $?"; cat /proc/loadavg
done
echo "== nopin $(date)"; cat /proc/loadavg
CERA_PIN=0 bash experiments/lfm3-bench.sh yoga-linux-nopin runs/models/LFM3-1.7B-Q4_K_M.gguf cera
echo "exit $?"; cat /proc/loadavg
echo DONE
