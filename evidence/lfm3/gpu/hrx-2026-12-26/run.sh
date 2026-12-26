#!/bin/sh
# A/B/A on the yoga7 under Pop: Vulkan b13710, HRX (llama.cpp 9d50d17f7 + gfx1153 row), Vulkan; then HRX under strace.
H=$(cd "$(dirname "$0")" && pwd); V=/root/llama-vk/llama-b13710
M=${M:-/mnt/p5/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf}
O=$H/out; mkdir -p $O
ARGS="-m $M -ngl 99 -t 4 -p 512,2048 -n 128 -r 3 -o md"
{ date; uname -a; system76-power profile; sha256sum $M; } > $O/env.txt 2>&1
(cd $H && LD_LIBRARY_PATH=$H ./llama-bench --list-devices) > $O/hrx-devices.txt 2>&1
(cd $V && ./llama-bench $ARGS) > $O/1-vulkan.md 2> $O/1-vulkan.err
(cd $H && LD_LIBRARY_PATH=$H ./llama-bench $ARGS) > $O/2-hrx.md 2> $O/2-hrx.err
(cd $V && ./llama-bench $ARGS) > $O/3-vulkan.md 2> $O/3-vulkan.err
cd $H; export LD_LIBRARY_PATH=$H
strace -f -tt -T -yy -X raw -e trace=openat,open,ioctl,mmap,munmap,close -o $O/strace.txt \
  ./llama-bench -m $M -ngl 99 -t 4 -p 64 -n 16 -r 1 -o md > $O/strace-bench.md 2> $O/strace-bench.err
strace -f -c -o $O/strace-summary.txt ./llama-bench -m $M -ngl 99 -t 4 -p 64 -n 16 -r 1 -o md > /dev/null 2>&1
date >> $O/env.txt; echo done > $O/DONE
