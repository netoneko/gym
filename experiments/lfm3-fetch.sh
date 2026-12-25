#!/bin/bash
set -euo pipefail
model=${1:-runs/models/LFM3-1.7B-Q4_K_M.gguf}
revision=cd0c74c575b5c416f3011b5b4c298077f26ca8c2
sha=3793e1e6e2266919d6e015287221b41100175a98eddaba92e111aed3b05c93c4
mkdir -p "$(dirname "$model")"
if [[ ! -f $model ]]; then
    df -h /
    # Budget the full file plus the required 2 GiB reserve, even when resuming.
    available=$(df -Pk / "$(dirname "$model")" | awk 'NR > 1 && (!seen++ || $4 < min) {min=$4} END {print min}')
    (( available >= 2097152 + 1073850 )) || { echo "Insufficient disk space for GGUF" >&2; exit 1; }
    url=https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF/resolve/$revision/LFM3-1.7B-Q4_K_M.gguf
    curl -fL --retry 3 -C - -o "$model.part" "$url"
    sha256sum -c <<< "$sha  $model.part"
    mv "$model.part" "$model"
else
    sha256sum -c <<< "$sha  $model"
fi
