#!/usr/bin/env bash
# Run from the Gym root, with the pinned local Bonsai and capture services ready.
set -euo pipefail
: "${GYM_RUN_MODEL:?set GYM_RUN_MODEL to the verified local Bonsai GGUF}"
expected=1f884aa56aacd2bbbb2e4b7abaead2b1102b74a9c75a23fc33dab916813a384d
printf '%s  %s\n' "$expected" "$GYM_RUN_MODEL" | nice -n 19 sha256sum -c --status
export GYM_BIN=/usr/bin/nice
export GYM_LLAMA_REV=9d50d17f7
export GYM_RUN_SUMMARY=../task-management-map.md
export GYM_CHECK_DECODE=1
export PYTHONPATH="runs/pydeps${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

code=experiments/task-management
record() {
    local label=$1
    shift
    bash experiments/record.sh "bonsai-map-$label" -n 19 python3 "$@"
}
stock() {
    local phase=$1
    record "stock-$phase" "$code/episode.py" "$phase"
    record "outcomes-$phase" "$code/outcomes.py" "$phase"
    nice -n 19 python3 "$code/report.py"
}
probes() {
    local phase=$1
    record "capture-$phase" "$code/capture_decisions.py" "$phase"
    record "probes-$phase" "$code/probes.py" "$phase"
    nice -n 19 python3 "$code/report.py"
}
case "${1:-all}" in
    audit)
        mkdir -p runs/task-management/tmp
        TMPDIR="$PWD/runs/task-management/tmp" record audit "$code/fixtures.py" check
        ;;
    fit) stock fit; probes fit ;;
    fit-probes)
        record outcomes-fit "$code/outcomes.py" fit
        nice -n 19 python3 "$code/report.py"
        probes fit
        ;;
    test) stock test; probes test ;;
    all) stock fit; probes fit; stock test; probes test ;;
    *) echo "usage: $0 [audit|fit|fit-probes|test|all]" >&2; exit 2 ;;
esac
