#!/usr/bin/env bash
# From the Gym root, after the benchmark, with a stock CPU build.
set -euo pipefail
umask 077
dir=experiments/tool-activations
export GYM_LLAMA_REV=7c3a2127f64eb579177cd73ac1a3d83f01a1d545
if [[ -n ${STOCK_REPO:-} ]]; then
    # Export the stock revision into ignored build space. Never switch the donor checkout.
    export LLAMA_DIR="$PWD/target/llama-$GYM_LLAMA_REV"
    mkdir -p "$LLAMA_DIR"
    git -C "$STOCK_REPO" archive "$GYM_LLAMA_REV" CMakeLists.txt LICENSE cmake licenses \
        include ggml src vendor | tar -x -C "$LLAMA_DIR"
    export GIT_CEILING_DIRECTORIES="$PWD/target"
    cmake -S "$LLAMA_DIR" -B "$LLAMA_DIR/build" -DCMAKE_BUILD_TYPE=Release \
        -DGGML_NATIVE=OFF -DLLAMA_BUILD_COMMON=OFF -DLLAMA_BUILD_APP=OFF \
        -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
    cmake --build "$LLAMA_DIR/build" --target llama -j 2
    export LLAMA_LIB="$LLAMA_DIR/build/bin"
else
    export LLAMA_DIR=${LLAMA_DIR:-../llama.cpp}
    test "$(git -C "$LLAMA_DIR" rev-parse HEAD)" = "$GYM_LLAMA_REV"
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
mkdir -p runs
out=$(mktemp -d runs/tool-"$mode"-XXXXXXXX)
echo "Analysis in $out" >&2
# record.sh keeps the raw data and stderr even if capture fails.
nice -n 19 bash experiments/record.sh "ministral-$mode" "$dir/capture.py" \
    "${CARGO_TARGET_DIR:-target}/debug/gym" "$1" "${2:?transcripts}" "$mode" \
    > "$out/capture.jsonl"
nice -n 19 python3 "$dir/analyze.py" "$out/capture.jsonl" > "$out/scores.jsonl"
head -1 "$out/scores.jsonl"
