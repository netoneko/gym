#!/bin/bash
# Stage stock llama-bench from Alpine's llama.cpp 1.1.1 package on Akuma.
# Source from the Gym checkout. Alpine ships llama-bench only as
# libllama-bench-impl.so, so this links a three-line main against it. ggml
# loads every CPU plugin it finds beside the executable and picks by cpuid,
# so each configuration gets its own directory under runs/llama-bench:
#   zen4-blas  the stock set: zen4 CPU plugin plus the BLAS and RPC backends
#   zen4       the AVX-512 CPU plugin alone (needs Akuma d9733f62 or later)
#   haswell    the AVX2 CPU plugin alone
# Then, for example:
#   GYM_BIN=runs/llama-bench/zen4/llama-bench GYM_CPU_BACKEND=zen4 \
#     bash experiments/record.sh llama-bench-zen4 -m q.gguf -t 12 -o jsonl
set -euo pipefail
root=/root/llama-root
lib=$root/usr/lib
out=$PWD/runs/llama-bench
mkdir -p "$out"
printf '%s\n' \
    'int llama_bench(int, char **) __asm__("_Z11llama_benchiPPc");' \
    'int main(int argc, char **argv) { return llama_bench(argc, argv); }' > "$out/main.c"
gcc -O2 -o "$out/llama-bench" "$out/main.c" -L"$lib" -l:libllama-bench-impl.so \
    -Wl,-rpath,"$lib:$lib/llama.cpp" -Wl,--allow-shlib-undefined \
    -Wl,--dynamic-linker="$root/lib/ld-musl-x86_64.so.1"
for cfg in zen4-blas zen4 haswell; do
    rm -rf "${out:?}/$cfg"
    mkdir "$out/$cfg"
    cp "$out/llama-bench" "$out/$cfg/"
    plugin=${cfg%-blas}
    ln -s "$lib/libggml-cpu-$plugin.so" "$out/$cfg/"
    if [[ $cfg == *-blas ]]; then
        ln -s "$lib/libggml-blas.so" "$lib/libggml-rpc.so" "$out/$cfg/"
    fi
done
# musl searches LD_LIBRARY_PATH before the rpath; keep the host's /usr/lib
# (a different libstdc++ and libcrypto) out of the way.
export LD_LIBRARY_PATH="$lib/llama.cpp:$lib"
