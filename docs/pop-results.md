# Pop!_OS measurements for the Akuma comparison

Results for [pop-comparison.md](pop-comparison.md), A to F, run on the
Yoga 7 under Pop!_OS on 2026-12-24 (21:41 to 22:27 UTC). The plan is in that
doc. This one holds only what was measured. Every invocation has a note in
[runs](runs/) under its `pop-` label. Raw output is in
[evidence/pop](../evidence/pop/), one file per label.

**Update 2026-12-25:** Akuma is now measured the same way, under a max-performance
profile: [akuma-max-results.md](akuma-max-results.md). With the governor out of the way,
Akuma matches Pop's Performance profile at 4 or more threads. What remains slower is one
and two threads, and start-up.

## Setup

- **Same bytes.** Akuma's root partition (p5) was mounted read-only at
  /mnt/akuma. /root/llama-root and /lib/ld-musl-x86_64.so.1 were linked into
  it, and the gym checkout was copied from it at aa8f95d (with runs/,
  target/ and q.gguf).
  - Model: SHA256 bd258782..., as on Akuma.
  - gym binary 2e0dd0c2... and llama-bench wrapper ccf8e742...: the same
    hashes as Akuma's later run notes (the fclk runs). The wrapper was
    not rebuilt; the one in runs/llama-bench was reused.
  - Correction: Akuma's first llama-bench matrix (llama-bench-*-p1/p2)
    used a scratchpad wrapper with hash 46b95414..., and its zen4-speed
    runs used gym 10945211.... So B and C are not byte-identical to the
    Akuma rows; llama.cpp 1.1.1 is the same. The fclk rows in
    [akuma.md](akuma.md) are the byte-identical comparison.
  - ggml, the CPU plugins, OpenBLAS and libllama 1.1.1 are the files on p5.
- **Library path.** The benchmarked binaries ran with `LD_LIBRARY_PATH`
  pinned to /root/llama-root, as experiments/akuma-llama-bench.sh does.
  Pop's own tools did not: record.sh's `sha256sum` and `git` ran through
  wrappers that unset `LD_LIBRARY_PATH`.
  - A first attempt without the wrappers failed in every record.sh call
    before the benchmark started. Pop's `sha256sum` loaded the musl
    `libcrypto` and died. Those notes are kept in
    [runs/pop-aborted](runs/pop-aborted/); no data came from them.
- **Machine state.**
  - Kernel 7.2.15-76070215-generic, BIOS TFCN21WW, microcode 0xb608038.
  - AC power, battery 97 % (not charging), lid open. No user session
    (greeter only), and nothing else running. 60 s of rest before the
    first run. The whole sequence ran detached (`nohup`), with no ssh
    session in the foreground.
  - amd_pstate active, governor powersave, boost on, THP madvise.
  - Profile Balanced (EPP balance_performance) for A to D and F.
  - Full environment: [runs/pop-env](runs/pop-env/).
- **Topology** (`lscpu -e`).
  - CPUs 0, 1, 6 and 7 are the two full cores, at 4.67 GHz maximum. CPU 0
    and 6 are SMT siblings, and so are 1 and 7.
  - CPUs 2-5 and 8-11 are four compact cores, at 3.43 GHz maximum.
- **turbostat** came from Ubuntu's linux-tools 7.3.9.
  - Installing it also installed linux-image 7.3.9 as Pop's next default
    boot entry. 7.2.15 is still `Pop_OS-oldkern`.
  - Every number here is from 7.2.15.

## Deviations from the plan

- **Akuma was not rerun.** The Akuma columns are the existing records in
  evidence/akuma (kernel 8bdce2d6). The plan asks for a fresh Akuma pass
  under the same rules. That is the next step on Akuma, and it should use
  both fabric configurations.
- **E** ran one pass of five samples per cell, not two interleaved passes.
- **Brightness changed during E.** It was 40 % at the start (backlight
  162165/400000). `system76-power profile battery` dropped it to 2 %, and
  later profile changes did not restore it. So the balanced and
  performance E cells ran at 2 %. It was set back to 162165 at the end.
- **F** started llama-server with serve.sh's arguments (port 18080). The
  zen4 plugin came from `GGML_BACKEND_PATH`: run from p5's /usr/bin,
  llama-server found no backend beside the executable.

## A. Core clock (runs/clock)

~~~
threads=1  mean_ghz=3.311
threads=1  mean_ghz=4.087
threads=1  mean_ghz=4.572
threads=6  mean_ghz=3.510  min=2.527  max=4.639
threads=12 mean_ghz=3.281  min=3.035  max=4.526
~~~

- The three single-thread runs differ (3.31, 4.09 and 4.57 GHz), most
  likely depending on whether the thread landed on a full or a compact
  core.
- At 6 threads the slowest thread ran at 2.53 GHz, so Linux shows the same
  kind of spread Akuma does.
- turbostat ran alongside and is in
  [runs/pop-power/pop-clock.tsv](runs/pop-power/).
- Akuma's record ([akuma.md](akuma.md), Core clock): 1 thread 3.41 then
  4.23 GHz; 6 threads 3.02 mean (1.36 to 4.50); 12 threads 2.63 mean (2.46
  to 2.94). Linux is higher at 6 and 12 threads and has no thread near
  1.36 GHz, so the half-rate thread on Akuma is not seen here.

### B. Stock llama-bench, tokens/s: median of 10 samples (min–max)

**pp512**

| Threads | zen4-blas Pop | zen4-blas Akuma | ratio | zen4 Pop | zen4 Akuma | ratio | haswell Pop | haswell Akuma | ratio |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 122.3 (121.8–123.4) | 86.6 (77.3–102.6) | 1.41 | 157.0 (155.1–157.4) | 117.7 (98.1–152.2) | 1.33 | 123.4 (122.7–124.1) | 116.5 (83.1–122.9) | 1.06 |
| 4 | 285.9 (255.9–328.9) | 261.5 (226.3–275.6) | 1.09 | 419.2 (402.3–436.3) | 339.7 (299.2–377.1) | 1.23 | 310.9 (303.8–313.5) | 258.0 (231.8–335.4) | 1.21 |
| 6 | 332.8 (305.9–371.9) | — | — | 516.4 (498.0–535.6) | — | — | 388.9 (387.5–390.2) | — | — |
| 8 | 122.7 (116.8–131.1) | 116.3 (113.6–120.3) | 1.06 | 509.4 (502.2–521.4) | 552.4 (479.3–597.4) | 0.92 | 386.6 (375.2–393.3) | 432.7 (381.4–462.3) | 0.89 |
| 10 | 95.2 (88.5–100.2) | — | — | 501.6 (498.3–505.0) | — | — | 390.7 (374.1–394.8) | — | — |
| 11 | 85.6 (79.9–91.9) | — | — | 493.6 (487.2–497.9) | — | — | 383.8 (382.5–389.6) | — | — |
| 12 | 93.8 (84.5–98.2) | 66.1 (64.2–66.7) | 1.42 | 478.9 (414.6–497.0) | 557.5 (530.0–583.6) | 0.86 | 381.8 (364.5–392.3) | 454.0 (444.2–468.1) | 0.84 |

**tg128**

| Threads | zen4-blas Pop | zen4-blas Akuma | ratio | zen4 Pop | zen4 Akuma | ratio | haswell Pop | haswell Akuma | ratio |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 44.2 (43.6–44.9) | 40.0 (26.4–43.0) | 1.10 | 44.1 (43.2–45.0) | 34.5 (27.5–43.0) | 1.28 | 42.9 (42.7–43.0) | 34.2 (27.5–43.2) | 1.25 |
| 4 | 67.4 (63.8–79.1) | 46.7 (39.1–47.8) | 1.44 | 64.9 (64.2–67.0) | 46.0 (45.0–48.1) | 1.41 | 63.1 (62.8–63.5) | 46.4 (45.1–47.6) | 1.36 |
| 6 | 70.7 (52.7–86.9) | — | — | 66.9 (66.7–67.3) | — | — | 66.0 (65.9–66.2) | — | — |
| 8 | 74.7 (64.9–85.0) | 50.3 (48.7–51.3) | 1.49 | 66.4 (66.2–66.8) | 50.0 (49.5–50.8) | 1.33 | 65.6 (64.2–66.3) | 50.3 (48.3–51.8) | 1.31 |
| 10 | 70.2 (65.1–85.1) | — | — | 66.3 (66.0–66.9) | — | — | 66.3 (65.8–66.8) | — | — |
| 11 | 70.5 (65.2–75.1) | — | — | 65.9 (59.8–66.3) | — | — | 66.3 (65.4–66.6) | — | — |
| 12 | 66.3 (61.4–69.6) | 48.3 (45.8–49.6) | 1.37 | 61.3 (17.0–65.6) | 48.6 (46.7–49.8) | 1.26 | 63.4 (58.8–66.1) | 48.8 (46.6–50.3) | 1.30 |

Ratio is Pop median / Akuma median. Akuma: gym `evidence/akuma/llama-bench-<cfg>-p1/p2` (1, 4, 8 threads) and `-t12fg-p1/p2` (12 threads, the foreground rerun); 6, 10 and 11 threads were not measured on Akuma.

### B extras (zen4 unless named)

| Cell | Pop median (min–max) |
|---|---:|
| tg128, 8 threads, --poll 0 | 66.3 (66.3–66.3) |
| tg128, 8 threads, --poll 100 | 66.3 (66.2–66.5) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, pp512, 1 threads | 121.9 (121.8–122.0) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, pp512, 4 threads | 272.9 (264.9–294.6) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, pp512, 6 threads | 312.2 (310.2–317.0) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, pp512, 8 threads | 122.9 (118.0–125.0) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, pp512, 10 threads | 94.0 (90.4–100.6) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, pp512, 11 threads | 89.0 (86.2–92.0) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, pp512, 12 threads | 98.1 (91.4–100.4) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, tg128, 1 threads | 43.6 (43.5–43.6) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, tg128, 4 threads | 63.9 (63.8–64.3) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, tg128, 6 threads | 66.5 (66.3–66.5) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, tg128, 8 threads | 66.7 (66.7–66.8) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, tg128, 10 threads | 66.4 (66.3–66.6) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, tg128, 11 threads | 66.3 (65.3–66.5) |
| zen4-blas, OPENBLAS_NUM_THREADS=1, tg128, 12 threads | 65.6 (64.1–65.7) |

### C. gym speed (zen4 plugin): prefill_tps / decode_tps median (min–max) over the non-warmup runs; load_s, context_s

| Threads | Pop prefill | Akuma prefill | ratio | Pop decode | Akuma decode | ratio | Pop load s | Akuma load s | Pop context s | Akuma context s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4-cold | 415.0 (414.4–415.8) | — | — | 59.7 (59.3–59.7) | — | — | 0.350 | — | 0.0093 | — |
| 1 | 161.5 (161.2–161.8) | 120.3 (119.6–120.4) | 1.34 | 41.8 (41.8–42.0) | 32.0 (30.8–32.6) | 1.31 | 0.261 | 0.765 | 0.0086 | 0.0645 |
| 2 | 286.1 (285.4–286.2) | 227.2 (226.6–240.8) | 1.26 | 50.8 (50.8–51.0) | 34.7 (34.0–36.5) | 1.46 | 0.262 | 0.492 | 0.0087 | 0.0591 |
| 4 | 415.8 (411.7–491.8) | 319.3 (317.1–322.8) | 1.30 | 59.8 (59.3–60.0) | 42.8 (42.1–44.6) | 1.40 | 0.350 | 0.631 | 0.0093 | 0.0764 |
| 6 | 518.5 (507.8–521.5) | 541.6 (480.7–554.5) | 0.96 | 62.0 (62.0–62.1) | 47.0 (46.5–47.4) | 1.32 | 0.262 | 0.622 | 0.0087 | 0.0752 |
| 8 | 500.5 (421.5–508.0) | 510.2 (508.3–550.1) | 0.98 | 61.4 (60.7–62.1) | 48.1 (48.1–48.2) | 1.28 | 0.259 | 0.625 | 0.0088 | 0.0742 |
| 10 | 495.1 (492.4–501.6) | 577.1 (555.7–581.9) | 0.86 | 62.0 (61.6–62.3) | 48.4 (48.1–50.0) | 1.28 | 0.263 | 0.631 | 0.0087 | 0.0738 |
| 12 | 491.4 (488.8–492.0) | 552.9 (543.8–558.5) | 0.89 | 61.3 (61.2–61.4) | 45.6 (42.4–45.9) | 1.35 | 0.264 | 0.540 | 0.0086 | 0.1144 |
| 8-12 | 494.1 (421.5–494.4) | — | — | 60.9 (60.7–61.1) | — | — | 0.269 | — | 0.0087 | — |
| 4-12 | 491.7 (489.3–491.8) | — | — | 60.0 (59.3–60.0) | — | — | 0.258 | — | 0.0088 | — |

Akuma: gym `evidence/akuma/zen4-speed-<T>.jsonl` (kernel 8bdce2d6, zen4). `4-cold` ran after `drop_caches`; `8-12` and `4-12` are decode/prompt thread splits.

### D. End-to-end experiment (plain tasks, inference only): mean ms per arm

| Run | arm | Pop mean ms | Akuma mean ms | ratio | rows identical to Akuma (command, tokens, score, gate) |
|---|---|---:|---:|---:|---|
| plain | always | 416 | 523 | 0.79 | 48/48 rows |
| plain | gated | 436 | 550 | 0.79 | 48/48 rows |
| plain | stock | 438 | 549 | 0.80 | 48/48 rows |
| plain-t8-b12 | always | 386 | 466 | 0.83 | 48/48 rows |
| plain-t8-b12 | gated | 409 | 505 | 0.81 | 48/48 rows |
| plain-t8-b12 | stock | 411 | 504 | 0.82 | 48/48 rows |

### E. Pop power profiles (system76-power): llama-bench 5 samples, median (min–max) tokens/s; package watts mean from turbostat

| Profile | cfg | pp512 t1 | pp512 t8 | pp512 t12 | tg128 t1 | tg128 t8 | tg128 t12 | PkgWatt mean / max |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| battery | zen4-blas | 119.6 (118.0–120.0) | 118.3 (114.5–121.7) | 89.5 (88.4–94.2) | 42.4 (42.3–42.5) | 65.1 (63.7–65.1) | 64.5 (61.3–64.7) | 10.5 / 12.1 |
| battery | zen4 | 154.3 (153.0–154.5) | 451.1 (450.1–451.7) | 452.6 (434.2–460.0) | 42.2 (41.9–42.2) | 64.5 (64.5–64.6) | 64.2 (61.7–64.7) | 9.5 / 13.4 |
| battery | haswell | 120.1 (120.1–120.3) | 354.6 (353.4–354.9) | 349.6 (343.6–354.7) | 41.4 (41.2–41.4) | 65.7 (65.6–65.7) | 63.3 (61.4–64.9) | 9.9 / 11.3 |
| balanced | zen4-blas | 122.1 (121.4–122.4) | 122.0 (119.4–126.6) | 90.6 (85.8–93.0) | 43.3 (43.3–43.4) | 65.8 (64.3–66.4) | 63.9 (59.8–65.5) | 12.8 / 14.9 |
| balanced | zen4 | 158.1 (157.8–158.4) | 519.5 (517.4–520.1) | 497.7 (478.4–499.7) | 43.7 (43.5–43.8) | 66.3 (66.2–66.6) | 65.7 (63.8–65.8) | 11.8 / 14.2 |
| balanced | haswell | 123.1 (122.5–123.2) | 396.6 (395.7–397.6) | 391.7 (375.0–393.1) | 42.4 (42.2–42.5) | 66.7 (66.6–66.8) | 66.1 (62.9–66.3) | 12.3 / 14.3 |
| performance | zen4-blas | 123.2 (123.1–123.5) | 124.7 (123.6–132.6) | 88.6 (85.4–94.9) | 45.2 (45.1–45.2) | 75.2 (75.1–76.0) | 72.2 (67.8–74.4) | 19.4 / 24.6 |
| performance | zen4 | 159.6 (159.4–160.1) | 584.5 (583.8–584.8) | 569.2 (560.9–584.5) | 44.8 (44.7–44.8) | 75.1 (74.8–75.2) | 74.2 (71.1–74.5) | 17.2 / 26.3 |
| performance | haswell | 125.8 (125.2–126.2) | 464.4 (463.9–465.5) | 473.1 (453.0–473.7) | 44.3 (44.2–44.3) | 75.2 (75.0–75.4) | 74.1 (69.9–74.3) | 18.0 / 26.2 |

| Profile | arm | plain mean ms (4/4) | PkgWatt mean / max |
|---|---|---:|---:|
| battery | always | 434 | 9.7 / 11.3 |
| battery | gated | 454 | 9.7 / 11.3 |
| battery | stock | 456 | 9.7 / 11.3 |
| balanced | always | 414 | 12.2 / 14.2 |
| balanced | gated | 434 | 12.2 / 14.2 |
| balanced | stock | 436 | 12.2 / 14.2 |
| performance | always | 368 | 21.2 / 24.3 |
| performance | gated | 387 | 21.2 / 24.3 |
| performance | stock | 388 | 21.2 / 24.3 |

B ran under Balanced. The E table is the Pop-side answer to the fabric
question. Akuma's fabric runs, from evidence/akuma llama-bench-zen4-fclk*:
tg128 at 8 threads is 44.7 tokens/s at fclk_max=1200 and 64.7 at 2000.

### F. llama-server (zen4, Balanced)

| Threads | start to /health, s | prompt tokens/s (5 tokens) | predicted tokens/s (99 tokens) |
|---:|---:|---:|---:|
| 4 | 0.65 | 130.5 | 67.0 |
| 8 | 0.65 | 125.3 | 64.9 |

The request was "The capital of France is", n_predict 128, temperature 0. It
stopped at 99 tokens. Responses are in evidence/pop/pop-server-*.json.

## What stands out

- **Decode is where Linux wins.**
  - zen4 tg128 runs 1.26 to 1.41 times Akuma's rate at every thread count.
    gym speed's decode runs 1.28 to 1.46 times Akuma's.
  - It barely depends on the Linux profile: 64.5 tokens/s at 8 threads
    under Battery at 9.5 W, against Akuma's 50.0.
  - Akuma's own fclk_max=2000 run gave 64.7. That matches Pop's Balanced
    66.3, and it points at the fabric clock that powersaved caps at 1200,
    not at the scheduler.
  - Under Performance, decode rises to 75.
- **Prefill depends on the thread count.**
  - At 1 to 4 threads Pop leads by 1.2 to 1.3 times. Its single-thread
    runs reached 4.57 GHz.
  - At 8 to 12 threads, Akuma's zen4 numbers (552 and 558) beat Pop
    Balanced (509 and 479, ratios 0.86 to 0.92). Pop Performance (584 and
    569, at 17 to 26 W) beats Akuma.
  - So at all-core prefill, Akuma already matches Linux. Balanced's EPP
    holds Linux back.
- **The BLAS collapse is not Akuma's.**
  - The stock zen4+BLAS set falls the same way on Linux: pp512 286 at 4
    threads, 333 at 6, 123 at 8 and 86 to 95 at 10 to 12.
  - `OPENBLAS_NUM_THREADS=1` does not change it (123 at 8 threads).
  - Prefill through the BLAS backend is slow on this machine under either
    kernel. Akuma's figure there (66 at 12 threads) is lower, but in the
    same place.
- **Model open and context creation are much faster on Linux.**
  - load_s is 0.26 s warm and 0.35 s cold (after `drop_caches`), against
    0.49 to 0.77 s on Akuma.
  - context_s is 0.009 s against 0.06 to 0.11 s: 7 to 13 times slower on
    Akuma, which suggests mmap/page-fault and allocation cost.
- **The end-to-end experiment matches bit for bit.**
  - All 48 rows of both runs (4/4 and 8/12) have identical commands,
    tokens, scores and gates to evidence/akuma/single-pass-routing-new-plain*.
  - Pop is about 20 % faster per arm (0.79 to 0.83 of Akuma's time), in
    line with the decode gap.
- **One collapsed sample on Linux too.** One zen4 tg128 sample at 12
  threads ran at 17.0 tokens/s. The other nine were 61 to 66. So
  an occasional 12-thread barrier stall also happens on Linux.
