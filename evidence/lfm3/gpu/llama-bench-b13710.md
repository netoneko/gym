# llama-bench b13710, Vulkan release build, yoga7 under Pop!_OS

Run 2026-12-25 15:51 local on the yoga7 (AMD Ryzen AI 7 445, Radeon 840M), Linux 7.3.9-76070309-generic,
`system76-power profile performance` (governor performance, EPP performance, boost on), AC power. Binary: the
official release tarball `llama-b13710-bin-ubuntu-vulkan-x64.tar.gz` from github.com/ggml-org/llama.cpp, unpacked
in /root/llama-vk (no system packages installed). Model: the pinned LFM3-1.7B-Q4_K_M.gguf (SHA256 3793e1e6...),
read from Akuma's p5 partition. Output copied verbatim from the session; the binary printed it to stdout and no
file was written on the device.

`vulkaninfo --summary`: AMD Radeon 840M Graphics (RADV GFX1153), driver radv, Vulkan 1.4.354.

```sh
M=/mnt/p5/src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf
./llama-bench -m $M -dev none -ngl 0 -t 8,12 -p 512,2048 -n 128 -r 3 -o md   # CPU only
./llama-bench -m $M -ngl 99 -t 4 -p 512,2048 -n 128 -r 3 -o md               # all layers on the GPU
```

```
| model                          |       size |     params | backend    | ngl | threads | dev          |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | ------: | ------------ | --------------: | -------------------: |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |   0 |       8 | none         |           pp512 |        310.80 ± 0.33 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |   0 |       8 | none         |          pp2048 |        302.98 ± 0.12 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |   0 |       8 | none         |           tg128 |         43.23 ± 0.16 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |   0 |      12 | none         |           pp512 |        320.06 ± 0.97 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |   0 |      12 | none         |          pp2048 |        310.02 ± 0.93 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |   0 |      12 | none         |           tg128 |         41.25 ± 0.13 |
ggml_vulkan: 0 = AMD Radeon 840M Graphics (RADV GFX1153) (radv) | uma: 1 | rebar: 1 | fp16: dot2 | bf16: 0 | fp8: 0 | fp4: 0 | warp size: 64 | shared memory: 65536 | int dot: 1 | matrix cores: KHR_coopmat
| model                          |       size |     params | backend    | ngl | threads |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | ------: | --------------: | -------------------: |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           pp512 |        696.90 ± 0.82 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |          pp2048 |        684.53 ± 0.31 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |       4 |           tg128 |         66.00 ± 0.33 |
```

The `backend` column reads Vulkan on the CPU rows because the build includes the Vulkan backend; `-dev none`
keeps every layer and every op on the CPU.
