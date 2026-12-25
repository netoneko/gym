# serve-q.sh MODEL: two 16k slots, decode on 8 threads, prefill on 12, q8_0 K cache
cd /src/github.com/netoneko/llama.cpp
M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-$1.gguf
GGML_CPU_THREAD_STATS=1 LD_LIBRARY_PATH=build/bin exec build/bin/llama-server -m $M -t 8 -tb 12 -c 32768 -np 2 -fa on -ctk q8_0 --jinja --host 0.0.0.0 --port 8080 --alias lfm3 --no-webui
