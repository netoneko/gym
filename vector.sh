#!/bin/sh
set -eu
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
for task in 'Inspect the host' 'Display the date' 'Read config' 'Check free memory' 'Locate a program' 'Count files'; do
    printf '%s\n' "<|im_start|>user\n$task. Respond with a concise shell command.<|im_end|>\n<|im_start|>assistant" >> "$dir/pos"
    printf '%s\n' "<|im_start|>user\n$task. Respond with a verbose prose explanation.<|im_end|>\n<|im_start|>assistant" >> "$dir/neg"
done
llama-cvector-generator -m q.gguf -ngl 0 -t 4 --method mean --positive-file "$dir/pos" --negative-file "$dir/neg" -o shell.gguf
