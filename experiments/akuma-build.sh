#!/bin/bash
set -euo pipefail
source experiments/akuma-env.sh
test -f "$LLAMA_DIR/include/llama.h"
test -f "$GYM_CPU_BACKEND"
bash experiments/fixtures.sh
cargo build --locked --release -j4
cargo test --locked -j4
cargo build --locked --release --features probe -j4
cargo test --locked --features probe -j4
