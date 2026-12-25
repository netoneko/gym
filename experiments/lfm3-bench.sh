#!/bin/bash
# Run in the foreground from Gym's root, with runtime paths set per docs/lfm3.md.
set -euo pipefail
platform=${1:?usage: lfm3-bench.sh PLATFORM MODEL [llama|cera|both]}
model=${2:?supply the pinned GGUF}
engine=${3:-both}
[[ $platform =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
case "$engine" in
    both) engines=(llama cera) ;;
    llama|cera) engines=("$engine") ;;
    *) echo "Unknown backend $engine" >&2; exit 2 ;;
esac
if [[ $engine != llama ]]; then
    test -x "${GYM_CERA_BIN:?set GYM_CERA_BIN to the Cera adapter}"
fi
bash experiments/lfm3-fetch.sh "$model" >&2
export OPENBLAS_NUM_THREADS=1 GYM_RUN_MODEL=$model GYM_CHECK_DECODE=1 GYM_RUN_SUMMARY=../lfm3.md
mkdir -p runs
out=$(mktemp -d "runs/lfm3-$platform.XXXXXX")
printf 'Results directory %s\n' "$out" >&2
{
    uname -srm
    command -v lscpu >/dev/null && lscpu
    cat /proc/loadavg 2>/dev/null || true
    for cpu in /sys/devices/system/cpu/cpufreq/policy0; do
        if [[ -r $cpu/scaling_governor ]]; then cat "$cpu/scaling_governor"; fi
    done
} > "$out/environment.txt"
read -r -a counts <<< "${GYM_BENCH_THREADS:-1 4 8 16}"
test "${#counts[@]}" -gt 0
failed=0
for threads in "${counts[@]}"; do
    [[ $threads =~ ^[1-9][0-9]?$ ]] && (( threads <= 64 )) || exit 2
    for backend in "${engines[@]}"; do
        row=$out/$backend-$threads
        if bash experiments/record.sh "lfm3-$platform-$backend-$threads" \
            speed --backend "$backend" "$model" "$threads" > "$row.tmp"; then
            mv "$row.tmp" "$row.jsonl"
        else
            mv "$row.tmp" "$row.failed"
            failed=1
        fi
    done
done
printf 'backend\tthreads\tload_ms\tcontext_ms\tttft_ms\tprefill_tok_s\tdecode_tok_s\n' | tee "$out/speed.tsv"
shopt -s nullglob
results=("$out"/*.jsonl)
if (( ${#results[@]} )); then
    jq -rsc '
      def med: sort | .[1];
      def r: (. * 100 | round) / 100;
      group_by([.backend, .threads])[] |
      if (map(.run)|sort) != [0,1,2,3] then error("incomplete speed rows") else
          .[0] as $first | map(select(.warmup==false)) |
          [$first.backend, $first.threads, ($first.load_s * 1000 | r),
           ($first.context_s * 1000 | r), (map(.ttft_s) | med * 1000 | r),
           (map(.prefill_tps) | med | r), (map(.decode_tps) | med | r)] | @tsv
      end' "${results[@]}" | tee -a "$out/speed.tsv"
fi
exit "$failed"
