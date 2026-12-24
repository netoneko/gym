#!/bin/sh
# Run inside a fresh disposable Alpine box only. Move extra CPU plugins aside.
set -eu
cd /usr/lib/llama.cpp
test -f libggml-cpu-haswell.so
mkdir -p disabled
for f in libggml-cpu-*.so; do
    [ "$f" = libggml-cpu-haswell.so ] || mv "$f" disabled/
done
