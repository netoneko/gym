#!/usr/bin/env bash
# From the Gym root, with a stock CPU build and frozen transcript inputs.
set -euo pipefail
umask 077
dir=experiments/tool-activations
mkdir -p runs/tmp
export TMPDIR="$PWD/runs/tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
unset GYM_CPU_BACKEND GGML_BACKEND_PATH
export GYM_LLAMA_REV=7c3a2127f64eb579177cd73ac1a3d83f01a1d545
if [[ -n ${STOCK_REPO:-} ]]; then
    # Export the stock revision into ignored build space. Never switch the donor checkout.
    export LLAMA_DIR="$PWD/target/llama-$GYM_LLAMA_REV"
    mkdir -p "$LLAMA_DIR"
    git -C "$STOCK_REPO" archive "$GYM_LLAMA_REV" CMakeLists.txt LICENSE cmake licenses \
        include ggml src vendor | tar -x -C "$LLAMA_DIR"
    printf '%s\n' "$GYM_LLAMA_REV" > "$LLAMA_DIR/.gym-stock-revision"
    export GIT_CEILING_DIRECTORIES="$PWD/target"
    cmake -S "$LLAMA_DIR" -B "$LLAMA_DIR/build" -DCMAKE_BUILD_TYPE=Release \
        -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF -DGGML_CUDA=OFF -DGGML_HIP=OFF \
        -DGGML_VULKAN=OFF -DGGML_METAL=OFF -DLLAMA_BUILD_COMMON=OFF -DLLAMA_BUILD_APP=OFF \
        -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
    cmake --build "$LLAMA_DIR/build" --target llama -j 2
    export LLAMA_LIB="$LLAMA_DIR/build/bin"
else
    export LLAMA_DIR=${LLAMA_DIR:-../llama.cpp}
    if [[ -f "$LLAMA_DIR/.gym-stock-revision" ]]; then
        test "$(< "$LLAMA_DIR/.gym-stock-revision")" = "$GYM_LLAMA_REV"
    else
        test "$(git -C "$LLAMA_DIR" rev-parse HEAD)" = "$GYM_LLAMA_REV"
    fi
    export LLAMA_LIB=${LLAMA_LIB:-"$LLAMA_DIR/build/bin"}
fi
export LD_LIBRARY_PATH="$LLAMA_LIB:${LD_LIBRARY_PATH:-}"
export GYM_RUN_MODEL=${1:?model}
export GYM_RUN_SUMMARY=../ministral-tool-activations.md
export GYM_BIN="$(command -v python3)" GYM_CHECK_DECODE=1 PYTHONDONTWRITEBYTECODE=1
mode=${3:-decision}
case "$mode" in decision|name|args) ;; *) exit 2 ;; esac
test -f "$LLAMA_LIB/libllama.so"
cargo test --locked --features probe -j 2
cargo build --locked --features probe -j 2
out=$(mktemp -d runs/tool-"$mode"-XXXXXXXX)
echo "Analysis in $out" >&2
# record.sh keeps the raw data and stderr even if capture fails.
if ! nice -n 19 bash experiments/record.sh "ministral-$mode" "$dir/capture.py" \
    "${CARGO_TARGET_DIR:-target}/debug/gym" "$1" "${2:?transcripts}" "$mode" \
    >/dev/null 2>"$out/record.log"; then
    cat "$out/record.log" >&2
    exit 1
fi
recorded=$(< "$out/record.log")
ln "$recorded/data.jsonl" "$out/capture.jsonl"
nice -n 19 python3 "$dir/verify.py" "$1" "$out/capture.jsonl" > "$out/checks.json"
nice -n 19 python3 "$dir/analyze.py" "$out/capture.jsonl" > "$out/scores.json"
echo "Checks and scores in $out"
