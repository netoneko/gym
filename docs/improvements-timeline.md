# Inference improvements on the Yoga 7

Both models use Q4_K_M. Rows follow the benchmark notes in order, with CPU parity before GPU work and Vulkan parity at the first near-match. Rates are tokens per second. Percentages compare the two values in the same row for each model. A dash indicates an unreported matched rate.

| Layer | LFM3-1.7B tok/s | Ministral 3B Instruct tok/s | Improvement | Fix |
|---|---:|---:|---|---|
| Linux CPU parity · decode | 50.46–50.55 vs. 50.45 | — | LFM3 ~0% | Match six-thread placement and use a no-OpenMP build. Move touchpad polling and the Wi-Fi station loop outside Akuma’s big kernel lock. |
| GPU offload · decode | 22–25 → ~34 | — | LFM3 +36–55% | Move Q6_K operations onto the GPU. |
| GPU kernels · decode | ~34 → ~40 sustained | — | LFM3 +18% | Use RDNA 3.5 matrix-vector kernels. |
| Weight layout · decode | ~40 → 42 sustained | — | LFM3 +5% | Pack gate/up and Q6_K down-projection weights. |
| GPU power policy · decode | 42 → 54.3 sustained | — | LFM3 +29% | Remove the high GPU clock floor that starved memory. |
| GPU kernels · decode | 54.3 → 57.9 | — | LFM3 +7% | Batch activation loads and pack Q4_K down-projection weights. |
| GPU kernels · decode | 57.9 → 66.35 | — | LFM3 +15% | Process two Q4_K rows per lane group. |
| Linux Vulkan parity · decode | 66.35 vs. 66.5 | 34.4 vs. 35.2, later build | LFM3 −0.2%, Ministral −2.3% | LFM3 reached parity with two Q4_K rows per lane group. Ministral approached parity after eligible multiply/add pairs were routed to the tuned kernels. |
| GPU kernels · prefill | 749 → 1,009 | — | LFM3 +35% | Use FP16 WMMA matrix instructions. |
| GPU kernels · prefill | 1,009 → 1,118 | — | LFM3 +11% | Fuse gate/up and short convolution to avoid intermediate writes. |
| Weight layout · decode | ~66 → 75.7 | — | LFM3 +15% | Give each GPU wave a contiguous run of weights to read. |
| GPU memory · decode | 75.7 → 85.4 | — | LFM3 +13% | Enable L2 caching after fixing mapping invalidation. |
| Whole stack · decode | 66.5 → 85.4 | 35.2 → 42.9 | LFM3 +28%, Ministral +22% | Compare Linux Vulkan with tuned Akuma HIP on the same laptop. |
| Whole stack · prefill | 698 → 1,147 | 346 → 529 | LFM3 +64%, Ministral +53% | Compare the same stacks on 512-token prefill. |
| GPU kernels · launch fusion | 66.4 → 66.9 | — | LFM3 +0.8% | Fuse convolution work and remove 48 launches per token. The change was within benchmark noise. |
| Server · speculative decode | 64.0 → 68.7 | — | LFM3 +7% | Use cheaper top-k sampling during speculative rounds. |
| GPU kernels · residual adds | ~67.0 → ~67.0 | 29.5 → 34.4 | LFM3 ~0%, Ministral +17% | Keep eligible multiply/add pairs separate so Ministral uses the tuned kernels. |
| Server · fixed lookup | — | 33.0 → 37.1 | Ministral +12% | Match four tokens and draft up to 15 on recorded requests. |
| GPU memory · controlled cache comparison | ~75 → ~83 | — | LFM3 ~+10%, Ministral +8% | Compare uncached and cached mappings with the same kernels. |
| Server · short lookup | 77.7 → 80.1, uncached | 47.3 → 47.3, cached | LFM3 +3%, Ministral 0% | Switch from longer lookup rules to matching and guessing one token. |
| Server · adaptive lookup | 87.6 → 90.3 | 47.7 → 49.2 | LFM3 +3%, Ministral +3% | Choose draft length from acceptance within the conversation. |
| Server · cross-request lookup | 90.3 → 92.0 | 49.2 → 52.8 | LFM3 +2%, Ministral +7% | Learn from previous requests as well. |
| Server · blended lookup | ~92.0 → 93.6 | ~52.9 → 53.9 | LFM3 +2%, Ministral +2% | Let multiple matching context lengths vote on the next token. |
| Server · same-task history replay | 90.4–90.8 → 113.9 | — | LFM3 +25–26% | Warm the lookup table with earlier runs of the same tasks to measure repeat-work speed. |

The parity rows show Akuma versus Linux, with Linux as the percentage baseline. The Vulkan milestones came from different builds. The two GPU caching rows describe the same fix under different conditions. Raw decode, prefill, and recorded-request replay use different workloads, so compare rates within each row.

[GPU benchmark notes](lfm3-gpu-840m.md) · [Akuma CPU parity measurements](https://github.com/netoneko/akuma/blob/481cb71cec50e5b4e21195cb95f2057269157896/docs/archive/LLAMA_DECODE_GAP_KVM_AND_AFFINITY.md)
