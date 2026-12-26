M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
dmesg > bench/dmesg-before.txt
date
LD_LIBRARY_PATH=build/bin build/bin/llama-bench -m $M -t 8,12 -p 512,2048 -n 128 -r 3 -o md
echo rc=$?
date
dmesg > bench/dmesg-after.txt
echo BENCH-DONE
