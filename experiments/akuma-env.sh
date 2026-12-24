# Source from the Gym checkout. Use only the selected AVX2 plugin.
export LLAMA_DIR="$PWD/runs/headers" LLAMA_LIB="$PWD/runs/native"
root=/root/llama-root/usr/lib
mkdir -p "$LLAMA_LIB"
ln -sf "$root/llama.cpp/libllama.so.1.1.1" "$LLAMA_LIB/libllama.so"
ln -sf "$root/libggml-base.so.1.2.0" "$LLAMA_LIB/libggml-base.so"
ln -sf "$root/libggml.so.1" "$LLAMA_LIB/libggml.so"
export LD_LIBRARY_PATH="$LLAMA_LIB:$root/llama.cpp:$root"
export OPENBLAS_NUM_THREADS=1 GYM_CPU_BACKEND="$root/libggml-cpu-haswell.so"
