# usage: bash runs/yoga-pin-bench.sh OSLABEL ; 2 passes x {fast c3, compact 3c, none} at 4 threads
export PATH=$PWD/runs/bbin:$PATH
source experiments/akuma-env.sh
export GYM_CERA_BIN=$PWD/runs/gym-cera GYM_BENCH_THREADS="4"
os=${1:?}
sleep 30
for rep in 1 2; do
  for p in c3 3c none; do
    echo "== rep $rep $p $(date)"
    if [ $p = none ]; then bash experiments/lfm3-bench.sh $os-pin-$p runs/models/LFM3-1.7B-Q4_K_M.gguf both
    else runs/pin $p bash experiments/lfm3-bench.sh $os-pin-$p runs/models/LFM3-1.7B-Q4_K_M.gguf both; fi
    echo "exit $?"
  done
done
echo DONE
