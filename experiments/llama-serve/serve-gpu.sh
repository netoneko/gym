# serve-gpu.sh QUANT: LFM3 on the Radeon 840M (port 8080, alias lfm3). Two 16k slots, F16 KV cache (the GPU's flash
# attention wants both halves of the cache in one type). Needs `gpu psp ring; gpu psp load; gpu queue; gpu gart` after boot.
B=/opt/llama-hip
M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-$1.gguf
LD_LIBRARY_PATH=$B:/opt/hip/lib exec $B/llama-server -m $M -ngl 99 -t 6 \
    -c 32768 -np 2 -fa on -ctk f16 -ctv f16 --jinja --host 0.0.0.0 --port 8080 --alias lfm3 --no-webui
