# Local Radeon 840M benchmark check

The Yoga 7 ran the installed Akuma HIP build on AC power. ROCm reported the Radeon 840M (gfx1153) and a 6,144 MiB GPU pool. All runs used Q4_K_M weights, 99 requested GPU layers, six CPU threads, flash attention, five samples per case, and the installed bench binary and libraries. The run records pin the model and binary hashes. The installed binary reports an unknown source commit. No GPU clock ceiling was applied for these runs. A spot check during LFM3 reported a GPU clock of 2,742 MHz and fabric clock of 1,196 MHz.

| Run | Decode tg128, tok/s | Prefill pp512, tok/s | Decode vs. historical peak | Prefill vs. historical peak |
|---|---:|---:|---:|---:|
| [Ministral 3B Instruct](runs/20261229T123422Z-gpu-local-Ministral-3-3B-Instruct-2512-Q4_K_M-7447.md) | 44.01 ± 0.45 | 530.81 ± 15.25 | +2.6% | +0.3% |
| [LFM3-1.7B](runs/20261229T123514Z-gpu-local-lfm3-7583.md) | 83.61 ± 3.04 | 1,147.63 ± 3.34 | −2.1% | +0.1% |
| [LFM3-1.7B repeat](runs/20261229T123557Z-gpu-local-lfm3-repeat-7669.md) | 83.18 ± 3.47 | 1,139.12 ± 23.89 | −2.6% | −0.7% |

Rates are means ± sample standard deviation. The [historical 2,900 MHz ceiling rows](lfm3-gpu-840m.md) were 42.9 decode and 529 prefill for Ministral, and 85.4 decode and 1,147 prefill for LFM3. The current LFM3 decode means are slightly below that reference and samples varied between runs. The clock policy and installed build were not matched, so these numbers establish current GPU operation and throughput close to the recorded range. They leave the cause of the small gap unresolved.

All six benchmark rows completed, with no decode failures reported in stderr. The HIP loader emitted kernel-registration warnings, retained in the raw stderr logs. No agent or Goose performance claim follows from this synthetic benchmark.

```text
f7445c60354a7e7f6ba58efbdea70a6164c9d47f7dee9acfc573f1c48070e009  /opt/llama-hip/libggml-hip.so.1
6afdc33c9603dfbadcd520f696380159b49fe93dc9063cf1b6f1d48b76775556  /opt/hip/lib/libamdhip64.so
```
