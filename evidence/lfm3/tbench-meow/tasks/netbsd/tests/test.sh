#!/bin/bash
# Loose check on the last command's output: a NetBSD amd64 install image URL. The final answer is judged by hand.
set -eu
out=$(cat /logs/agent/stdout)
reward=0
if echo "$out" | grep -qiE 'https?://[^ ]*netbsd[^ ]*amd64[^ ]*\.(iso|img(\.gz)?)'; then reward=1; fi
echo "$reward" > /logs/verifier/reward.txt
