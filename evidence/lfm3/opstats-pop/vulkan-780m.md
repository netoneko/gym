# Vulkan on the 780M (pop, Linux), 2026-12-25

llama.cpp fork `akuma` at 9d50d17f7, `-DGGML_VULKAN=ON`, RADV PHOENIX (coopmat, int dot), LFM3-1.7B Q4_K_M,
`llama-bench -ngl 99 -fa 1`.

| test | K cache | tok/s |
|---|---|---|
| pp512 | q8_0 | 1391.7 ± 10.9 |
| pp2048 | q8_0 | 1350.3 ± 0.6 |
| tg128 | q8_0 | 69.2 ± 0.1 |
| pp512 @ d14336 | q8_0 | 930.6 ± 41.8 |
| tg64 @ d14336 | q8_0 | 59.1 ± 0.6 |
| pp512 @ d14336 | f16 | 989.7 ± 44.3 |
| tg64 @ d14336 | f16 | 60.0 ± 0.6 |

Against the CPU (pop 8 threads: pp512 ~328, tg 40; yoga7 Akuma 8 threads at 14k with q8_0 K: pp 176, tg 28.2):
prefill 4-5x, decode 1.7x empty and 2.1x at 14k. On the GPU a q8_0 K cache does not help.
