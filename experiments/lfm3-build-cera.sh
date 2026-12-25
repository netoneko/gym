#!/bin/bash
# Run from Gym's root. Builds the CPU-only adapter against Cera's own lockfile.
set -euo pipefail
revision=593a77cc4325920b2a37d76e0b5c132aca14aa72
source_dir=$PWD/runs/cera-$revision
mkdir -p runs
disk_budget() {
    df -h /
    df -Pk / runs | awk 'NR > 1 && $4 < 3145728 {low=1} END {exit low}' ||
        { echo "Need the 2 GiB reserve plus 1 GiB for Cera source/build" >&2; exit 1; }
}
if [[ ! -d $source_dir ]]; then
    disk_budget
    stage=$(mktemp -d "$PWD/runs/cera-source.XXXXXX")
    trap 'rm -rf "$stage"' EXIT
    curl -fsSL "https://codeload.github.com/hyeons-lab/cera/tar.gz/$revision" |
        tar -xz -C "$stage" --strip-components=1
    mv "$stage" "$source_dir"
    trap - EXIT
fi

example=$source_dir/cera/examples/gym-cera
mkdir -p "$example"
cp experiments/cera-adapter.rs "$example/main.rs"
cp src/inference_workload.rs "$example/inference_workload.rs"

target_args=()
if [[ -n ${CERA_TARGET:-} ]]; then
    target_args=(--target "$CERA_TARGET")
fi
disk_budget
(
    cd "$source_dir"
    CERA_GIT_SHA=$revision cargo "+${CERA_TOOLCHAIN:-stable}" build --locked --release \
        -p cera --example gym-cera --no-default-features \
        --features "${CERA_FEATURES:-parallel,mmap,avx512}" -j "${BUILD_JOBS:-4}" "${target_args[@]}"
)
bin=$source_dir/target/${CERA_TARGET:+$CERA_TARGET/}release/examples/gym-cera
printf 'export GYM_CERA_BIN=%q\n' "$bin"
