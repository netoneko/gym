ggml_vulkan: 0 = AMD Radeon 840M Graphics (RADV GFX1153) (radv) | uma: 1 | rebar: 1 | fp16: dot2 | bf16: 0 | fp8: 0 | fp4: 0 | warp size: 64 | shared memory: 65536 | int dot: 1 | matrix cores: KHR_coopmat
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |   q8_0 |   1 |           pp512 |        613.14 ± 5.96 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |   q8_0 |   1 |          pp2048 |       582.43 ± 12.83 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |   q8_0 |   1 |           tg128 |         54.73 ± 0.74 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |   q8_0 |   1 |  pp512 @ d14336 |        389.80 ± 2.36 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |   q8_0 |   1 |   tg64 @ d14336 |         41.85 ± 0.13 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |   q8_0 |   1 |  pp512 @ d24576 |        317.24 ± 5.93 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |   q8_0 |   1 |   tg64 @ d24576 |         37.09 ± 0.18 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |    f16 |   1 |  pp512 @ d14336 |        427.70 ± 0.23 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |    f16 |   1 |   tg64 @ d14336 |         43.77 ± 0.18 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |    f16 |   1 |  pp512 @ d24576 |        349.05 ± 0.73 |
| lfm3 1.7B Q4_K - Medium        |   1.02 GiB |     1.73 B | Vulkan     |  99 |    f16 |   1 |   tg64 @ d24576 |         36.97 ± 0.81 |
| lfm3 1.7B Q3_K - Medium        | 864.65 MiB |     1.73 B | Vulkan     |  99 |   1 |           pp512 |        568.92 ± 0.46 |
| lfm3 1.7B Q3_K - Medium        | 864.65 MiB |     1.73 B | Vulkan     |  99 |   1 |           tg128 |         46.12 ± 0.73 |
