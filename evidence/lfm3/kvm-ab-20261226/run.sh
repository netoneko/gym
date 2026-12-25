#!/bin/sh
# Same bench on both kernels: decode (tg) and prefill (pp), repack on and off, 8 threads.
export LD_LIBRARY_PATH=/bench/bin
for rp in 1 0; do
  /bench/bin/llama-bench -m /bench/m.gguf -t 8 -p 256 -n 128 -r 5 --repack $rp 2>&1 | grep -E '^\|'
done
echo BENCH-DONE
