cd /src/github.com/netoneko/gym-lfm3
export PATH=$PWD/runs/bbin:$PATH
source experiments/akuma-env.sh
export GYM_CERA_BIN=$PWD/runs/gym-cera GYM_BENCH_THREADS="8 12"
for mode in 0 1 0 1; do
  echo anonfault=$mode > /dev/power; echo filefault=$mode > /dev/power
  echo "== faults=$mode $(date)"
  bash experiments/lfm3-bench.sh yoga-akuma-ff$mode runs/models/LFM3-1.7B-Q4_K_M.gguf llama
  echo "exit $?"
done
echo FFAB-DONE
