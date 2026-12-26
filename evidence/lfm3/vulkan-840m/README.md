# Radeon 840M (yoga7, Pop!_OS, Linux 7.3.9), Vulkan, 2026-12-25

Fork 9d50d17f7 built on the yoga with -DGGML_VULKAN=ON (RADV GFX1153), LFM3-1.7B Q4_K_M, -ngl 99 -fa 1. `llama-bench-balanced.md`: system76-power Balanced profile (K cache q8_0 and f16); `llama-bench-performance.md`: Performance profile (f16 K). Performance: pp512 697, tg128 63.8, at 14k pp 468 / tg 49.4, at 24k pp 400 / tg 42.4. Balanced is 12-14% slower. Q3_K_M decodes slower than Q4_K_M here (46.1 vs 54.7, Balanced).
