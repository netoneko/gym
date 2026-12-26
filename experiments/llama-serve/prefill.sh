cd /src/github.com/netoneko/llama.cpp
M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
export LD_LIBRARY_PATH=build/bin
echo "== threads x ubatch, pp512"
build/bin/llama-bench -m $M -t 8,12 -ub 512,1024,2048 -b 2048 -p 512 -n 0 -r 3 -o md
echo "== pp2048 threads x ubatch"
build/bin/llama-bench -m $M -t 8,12 -ub 512,2048 -b 2048 -p 2048 -n 0 -r 2 -o md
echo "== depth 14k, f16 vs q8_0 KV"
build/bin/llama-bench -m $M -t 8 -fa 1 -ctk f16,q8_0 -ctv f16,q8_0 -d 14336 -p 512 -n 64 -r 2 -o md
echo PF-DONE
