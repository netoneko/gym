M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
dmesg > bench/dmesg-depth-before.txt
date
LD_LIBRARY_PATH=build/bin build/bin/llama-bench -m $M -t 8 -p 512 -n 64 -d 0,1024,2048,4096,8192 -r 2 -o md
echo rc=$?
date
dmesg > bench/dmesg-depth-after.txt
echo BENCH-DONE
