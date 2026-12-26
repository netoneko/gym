# serve-q.sh QUANT: the yoga7 production llama-server on Akuma (port 8080, alias lfm3).
# Two 16k slots, q8_0 K cache, flash attention.
#
# Built without OpenMP (GGML_OPENMP=OFF, in /root/build-noomp): ggml's own threadpool spins at
# its barriers, where libgomp sleeps in futexes, and an Akuma futex wake costs ~10 us more than
# Linux's (docs/runs/20261226T030000Z-lfm3-barrier-cost-akuma-vs-linux.md).
# Decode: 6 threads, one per physical core (CPUs 0-5; n+6 is n's SMT sibling) - 49.9 tok/s in
# llama-bench vs 48.0 for 8 free threads and 14.4 for 12. Prefill: 11 free threads - pp512 299.9
# vs 265.2 for 12; its own mask, or it would inherit decode's strict 6-CPU one.
# The OpenMP setup this replaced: serve-q-openmp.sh.
B=${LLAMA_BIN:-/root/build-noomp/bin}
M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-$1.gguf
GGML_CPU_THREAD_STATS=1 LD_LIBRARY_PATH=$B exec $B/llama-server -m $M \
    -t 6 -C 3f --cpu-strict 1 \
    -tb 11 -Cb fff --cpu-strict-batch 0 \
    -c 32768 -np 2 -fa on -ctk q8_0 --jinja --host 0.0.0.0 --port 8080 --alias lfm3 --no-webui
