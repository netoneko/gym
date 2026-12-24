#!/bin/sh
set -eu
file=q.gguf
sha=bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517
if [ ! -f "$file" ]; then
    curl -fL --retry 3 -C - -o "$file.part" https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/resolve/6ab461498e2023f6e3c1baea90a8f0fe38ab64d0/Qwen3.5-0.8B-Q4_K_M.gguf
    echo "$sha  $file.part" | sha256sum -c -
    mv "$file.part" "$file"
fi
echo "$sha  $file" | sha256sum -c -
