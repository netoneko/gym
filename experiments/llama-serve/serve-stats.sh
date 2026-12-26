M=/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
C=${CTX:-32768}
GGML_CPU_THREAD_STATS=1 LD_LIBRARY_PATH=build/bin exec build/bin/llama-server -m $M -t 8 -c $C -np ${NP:-1} --jinja --host 0.0.0.0 --port 8080 --alias lfm3 --no-webui
