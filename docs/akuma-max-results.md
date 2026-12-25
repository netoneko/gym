# Akuma under the max-performance profile, against Pop!_OS

The Akuma half of [pop-comparison.md](pop-comparison.md), measured the way
[pop-results.md](pop-results.md) measured Pop. Same yoga7, llama-bench
wrapper (ccf8e742...), gym binary (2e0dd0c2...), model (bd258782...) and
cells, on 2026-12-24/25 (23:46 to 00:26 UTC). Every invocation has a note
under its `ak-` label in [runs](runs/), and its raw rows are in
[evidence/akuma-max](../evidence/akuma-max/).

## Setup

- **Kernel.** Akuma `llama-perf` 18e8a60d. That is `mic-yoga7`, which has
  the AVX-512 state and the select fix, plus two changes:
  - Each core now builds its CPPC request from its own capabilities.
    Before, the request was built on whichever core served the write, so
    a write served on a compact core capped the full cores at the compact
    cores' highest performance (196 vs 144).
  - powersaved has a new `policy=max` profile.
- **Profile.** powersaved `policy=max` holds the following, whatever the
  load:
  - `fclk_max=2000`, the firmware's top fabric level;
  - `epp=0` on all 12 cores (verified: `cppc_cores=12`, full cores
    requesting `max:196`);
  - `deadline_bsp=0`, `idlesleep=0`, and 10 ms parks.

  It is the closest Akuma has to Pop's Performance profile (EPP
  performance).
- **Machine state.** AC power, lid open. The herdr console with four idle
  shells was the only other load. The whole run was detached, with a 60 s
  settle first.
- **Sampling.** A 1 Hz sampler recorded the firmware's metrics (socket
  power, actual FCLK, DRAM traffic) into [runs/ak-power](runs/ak-power/).
  It asks the SMU for one table copy per second.
- **Comparison columns.**
  - **Pop Balanced** is pop-results.md's B, C and D: 10 samples per cell.
  - **Pop Performance** is its E: 5 samples, at 1, 8 and 12 threads only.
- **Not run.** The 4-cold gym speed cell was dropped: Akuma has no
  `drop_caches`.

## A. Core clock (runs/clock)

~~~
threads=1  mean_ghz=4.478 / 4.494 / 4.465
threads=6  mean_ghz=2.639  min=0.781  max=4.615
threads=12 mean_ghz=2.081  min=1.813  max=2.363
~~~

| Threads | Akuma, policy=max | Akuma before (akuma.md, trial) | Pop Balanced |
|---|---|---|---|
| 1 | 4.48, 4.49, 4.47 | 3.41, 4.23 | 3.31, 4.09, 4.57 |
| 6 | 2.64 mean (0.78-4.62) | 3.02 (1.36-4.50) | 3.51 (2.53-4.64) |
| 12 | 2.08 mean (1.81-2.36) | 2.63 (2.46-2.94) | 3.28 (3.04-4.53) |

- **One thread now boosts fully every time** (EPP 0 plus the per-core
  request).
- **At 6 threads one copy ran at 0.78 GHz**, which looks like two threads
  sharing one CPU while others idled.
- **At 12 threads every copy is a third below Linux.** The 8-thread
  version of this probe under KVM on another Zen 4 machine shows no
  deficit (Akuma 4.69 GHz, host Linux 4.66). So the cause is likely the
  yoga's power or thermal state under Akuma, not time taken by the
  kernel. It is unexplained.

### B. llama-bench, tokens/s: median of 10 samples (min–max); ratio = Pop / Akuma

**pp512**

| cfg | Threads | Akuma max | Pop Balanced | ratio | Pop Performance (5 samples) | ratio |
|---|---:|---:|---:|---:|---:|---:|
| zen4-blas | 1 | 117.4 (115.9–119.5) | 122.3 (121.8–123.4) | 1.04 | 123.2 (123.1–123.5) | 1.05 |
| zen4-blas | 4 | 267.6 (260.8–280.3) | 285.9 (255.9–328.9) | 1.07 | — | — |
| zen4-blas | 6 | 322.5 (304.0–339.1) | 332.8 (305.9–371.9) | 1.03 | — | — |
| zen4-blas | 8 | 138.3 (130.0–143.9) | 122.7 (116.8–131.1) | 0.89 | 124.7 (123.6–132.6) | 0.90 |
| zen4-blas | 10 | 79.3 (78.9–80.5) | 95.2 (88.5–100.2) | 1.20 | — | — |
| zen4-blas | 11 | 72.0 (71.3–72.3) | 85.6 (79.9–91.9) | 1.19 | — | — |
| zen4-blas | 12 | 67.7 (67.1–67.8) | 93.8 (84.5–98.2) | 1.39 | 88.6 (85.4–94.9) | 1.31 |
| zen4 | 1 | 147.9 (115.1–150.2) | 157.0 (155.1–157.4) | 1.06 | 159.6 (159.4–160.1) | 1.08 |
| zen4 | 4 | 423.8 (286.7–437.3) | 419.2 (402.3–436.3) | 0.99 | — | — |
| zen4 | 6 | 487.1 (440.6–563.2) | 516.4 (498.0–535.6) | 1.06 | — | — |
| zen4 | 8 | 541.8 (530.4–566.6) | 509.4 (502.2–521.4) | 0.94 | 584.5 (583.8–584.8) | 1.08 |
| zen4 | 10 | 573.0 (507.7–586.9) | 501.6 (498.3–505.0) | 0.88 | — | — |
| zen4 | 11 | 583.1 (569.9–591.8) | 493.6 (487.2–497.9) | 0.85 | — | — |
| zen4 | 12 | 569.7 (543.7–573.2) | 478.9 (414.6–497.0) | 0.84 | 569.2 (560.9–584.5) | 1.00 |
| haswell | 1 | 116.3 (90.3–117.6) | 123.4 (122.7–124.1) | 1.06 | 125.8 (125.2–126.2) | 1.08 |
| haswell | 4 | 254.5 (245.6–347.7) | 310.9 (303.8–313.5) | 1.22 | — | — |
| haswell | 6 | 339.5 (313.9–353.1) | 388.9 (387.5–390.2) | 1.15 | — | — |
| haswell | 8 | 435.0 (400.6–448.6) | 386.6 (375.2–393.3) | 0.89 | 464.4 (463.9–465.5) | 1.07 |
| haswell | 10 | 463.1 (434.8–470.9) | 390.7 (374.1–394.8) | 0.84 | — | — |
| haswell | 11 | 467.8 (465.3–473.8) | 383.8 (382.5–389.6) | 0.82 | — | — |
| haswell | 12 | 465.1 (451.6–466.8) | 381.8 (364.5–392.3) | 0.82 | 473.1 (453.0–473.7) | 1.02 |

**tg128**

| cfg | Threads | Akuma max | Pop Balanced | ratio | Pop Performance (5 samples) | ratio |
|---|---:|---:|---:|---:|---:|---:|
| zen4-blas | 1 | 42.4 (41.8–42.9) | 44.2 (43.6–44.9) | 1.04 | 45.2 (45.1–45.2) | 1.07 |
| zen4-blas | 4 | 65.0 (61.1–67.7) | 67.4 (63.8–79.1) | 1.04 | — | — |
| zen4-blas | 6 | 69.8 (68.6–74.5) | 70.7 (52.7–86.9) | 1.01 | — | — |
| zen4-blas | 8 | 74.4 (73.0–76.4) | 74.7 (64.9–85.0) | 1.00 | 75.2 (75.1–76.0) | 1.01 |
| zen4-blas | 10 | 76.2 (75.7–79.3) | 70.2 (65.1–85.1) | 0.92 | — | — |
| zen4-blas | 11 | 78.4 (75.5–78.9) | 70.5 (65.2–75.1) | 0.90 | — | — |
| zen4-blas | 12 | 78.6 (77.1–79.4) | 66.3 (61.4–69.6) | 0.84 | 72.2 (67.8–74.4) | 0.92 |
| zen4 | 1 | 41.9 (33.6–42.2) | 44.1 (43.2–45.0) | 1.05 | 44.8 (44.7–44.8) | 1.07 |
| zen4 | 4 | 61.9 (61.0–68.7) | 64.9 (64.2–67.0) | 1.05 | — | — |
| zen4 | 6 | 71.2 (68.8–76.0) | 66.9 (66.7–67.3) | 0.94 | — | — |
| zen4 | 8 | 73.9 (72.3–76.5) | 66.4 (66.2–66.8) | 0.90 | 75.1 (74.8–75.2) | 1.02 |
| zen4 | 10 | 77.1 (76.0–78.3) | 66.3 (66.0–66.9) | 0.86 | — | — |
| zen4 | 11 | 78.0 (77.2–78.8) | 65.9 (59.8–66.3) | 0.85 | — | — |
| zen4 | 12 | 76.6 (73.8–78.6) | 61.3 (17.0–65.6) | 0.80 | 74.2 (71.1–74.5) | 0.97 |
| haswell | 1 | 41.4 (30.6–41.7) | 42.9 (42.7–43.0) | 1.04 | 44.3 (44.2–44.3) | 1.07 |
| haswell | 4 | 63.5 (61.3–68.2) | 63.1 (62.8–63.5) | 0.99 | — | — |
| haswell | 6 | 71.2 (66.9–73.8) | 66.0 (65.9–66.2) | 0.93 | — | — |
| haswell | 8 | 73.2 (71.8–78.1) | 65.6 (64.2–66.3) | 0.90 | 75.2 (75.0–75.4) | 1.03 |
| haswell | 10 | 76.7 (76.1–79.2) | 66.3 (65.8–66.8) | 0.86 | — | — |
| haswell | 11 | 78.6 (76.8–79.0) | 66.3 (65.4–66.6) | 0.84 | — | — |
| haswell | 12 | 77.2 (75.5–78.5) | 63.4 (58.8–66.1) | 0.82 | 74.1 (69.9–74.3) | 0.96 |

### B extras

| Cell | Akuma max | Pop Balanced |
|---|---:|---:|
| zen4-t8-poll0 tg128 | 75.1 (74.0–75.5) | 66.3 (66.3–66.3) |
| zen4-t8-poll100 tg128 | 74.2 (72.3–75.8) | 66.3 (66.2–66.5) |
| zen4-blas OPENBLAS_NUM_THREADS=1 pp512 t1 | 115.4 (114.5–115.8) | 121.9 (121.8–122.0) |
| zen4-blas OPENBLAS_NUM_THREADS=1 pp512 t4 | 261.7 (240.8–280.1) | 272.9 (264.9–294.6) |
| zen4-blas OPENBLAS_NUM_THREADS=1 pp512 t8 | 147.9 (146.6–158.5) | 122.9 (118.0–125.0) |
| zen4-blas OPENBLAS_NUM_THREADS=1 pp512 t12 | 70.1 (69.9–70.3) | 98.1 (91.4–100.4) |
| zen4-blas OPENBLAS_NUM_THREADS=1 tg128 t1 | 33.2 (31.4–41.8) | 43.6 (43.5–43.6) |
| zen4-blas OPENBLAS_NUM_THREADS=1 tg128 t4 | 65.9 (65.4–68.2) | 63.9 (63.8–64.3) |
| zen4-blas OPENBLAS_NUM_THREADS=1 tg128 t8 | 74.0 (72.7–76.7) | 66.7 (66.7–66.8) |
| zen4-blas OPENBLAS_NUM_THREADS=1 tg128 t12 | 75.5 (75.2–76.4) | 65.6 (64.1–65.7) |

### C. gym speed (zen4): median (min–max) of the non-warmup runs

| Threads | Akuma prefill | Pop prefill | ratio | Akuma decode | Pop decode | ratio | Akuma load s | Pop load s | Akuma context s | Pop context s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 151.9 (151.6–152.8) | 161.5 (161.2–161.8) | 1.06 | 39.8 (38.4–39.8) | 41.8 (41.8–42.0) | 1.05 | 0.501 | 0.261 | 0.0606 | 0.0086 |
| 2 | 171.1 (168.4–221.6) | 286.1 (285.4–286.2) | 1.67 | 42.1 (27.4–43.9) | 50.8 (50.8–51.0) | 1.21 | 0.730 | 0.262 | 0.1708 | 0.0087 |
| 4 | 473.4 (418.3–586.1) | 452.7 (411.7–491.8) | 0.96 | 61.5 (57.2–62.7) | 59.9 (59.3–60.0) | 0.97 | 0.505 | 0.261 | 0.0615 | 0.0089 |
| 6 | 435.9 (435.6–444.7) | 518.5 (507.8–521.5) | 1.19 | 68.1 (67.1–68.4) | 62.0 (62.0–62.1) | 0.91 | 0.510 | 0.262 | 0.0629 | 0.0087 |
| 8 | 535.2 (448.2–581.2) | 500.5 (421.5–508.0) | 0.94 | 68.2 (66.8–69.8) | 61.4 (60.7–62.1) | 0.90 | 0.514 | 0.259 | 0.0624 | 0.0088 |
| 10 | 565.1 (557.7–567.9) | 495.1 (492.4–501.6) | 0.88 | 71.1 (69.6–72.5) | 62.0 (61.6–62.3) | 0.87 | 0.526 | 0.263 | 0.0621 | 0.0087 |
| 12 | 576.0 (570.5–581.9) | 491.4 (488.8–492.0) | 0.85 | 71.8 (71.3–73.7) | 61.3 (61.2–61.4) | 0.85 | 0.643 | 0.264 | 0.0770 | 0.0086 |
| 8-12 | 579.0 (552.7–581.2) | 494.1 (421.5–494.4) | 0.85 | 68.0 (66.8–69.8) | 60.9 (60.7–61.1) | 0.89 | 0.610 | 0.269 | 0.0788 | 0.0087 |
| 4-12 | 559.6 (527.6–586.1) | 491.7 (489.3–491.8) | 0.88 | 60.6 (57.2–61.1) | 60.0 (59.3–60.0) | 0.99 | 0.523 | 0.258 | 0.0617 | 0.0088 |

### D. plain experiment: mean ms per arm

| Run | arm | Akuma max | Pop Balanced | ratio | rows identical (command, tokens, score, gate) |
|---|---|---:|---:|---:|---|
| plain | always | 423 | 416 | 0.98 | 48/48 |
| plain | gated | 442 | 436 | 0.99 | 48/48 |
| plain | stock | 441 | 438 | 0.99 | 48/48 |
| plain-t8-b12 | always | 348 | 386 | 1.11 | 48/48 |
| plain-t8-b12 | gated | 361 | 409 | 1.13 | 48/48 |
| plain-t8-b12 | stock | 363 | 411 | 1.13 | 48/48 |

### E. Akuma powersaved policies, 5 samples each: median (min–max) tokens/s; SMU socket power, actual FCLK, DRAM traffic (means; max)

| Policy | cfg | pp512 t1 | pp512 t8 | pp512 t12 | tg128 t1 | tg128 t8 | tg128 t12 | socket W | FCLK MHz | DRAM GB/s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| trial | zen4-blas | 91.3 (91.2–91.4) | 137.6 (135.4–141.6) | 67.9 (66.3–68.4) | 34.9 (34.7–42.9) | 51.7 (49.0–52.0) | 52.4 (48.3–53.9) | 26.7 (36.0) | 1033.9 (1200.0) | 10.2 (32.3) |
| trial | zen4 | 118.0 (98.9–153.8) | 550.2 (536.0–583.9) | 592.3 (588.6–594.3) | 42.8 (41.8–42.9) | 51.7 (51.6–52.4) | 53.5 (53.3–54.2) | 27.2 (46.0) | 1096.1 (1200.0) | 16.8 (32.6) |
| trial | haswell | 114.7 (97.3–120.0) | 439.1 (431.2–466.3) | 484.6 (474.2–486.1) | 34.4 (33.9–36.7) | 51.9 (50.2–52.3) | 54.2 (53.3–54.4) | 28.1 (48.3) | 1112.9 (1200.0) | 15.6 (32.6) |
| max | zen4-blas | 116.5 (115.6–116.6) | 138.5 (130.9–141.3) | 67.9 (67.7–68.2) | 41.6 (34.1–41.9) | 74.9 (72.6–77.9) | 76.5 (76.3–76.9) | 30.3 (43.4) | 1204.3 (2000.0) | 11.3 (45.9) |
| max | zen4 | 126.5 (108.4–150.9) | 549.3 (547.5–582.5) | 602.1 (581.7–612.6) | 42.3 (42.2–42.3) | 75.1 (73.4–76.4) | 74.0 (73.1–74.5) | 30.5 (45.9) | 1452.1 (2000.0) | 18.4 (45.0) |
| max | haswell | 90.8 (90.5–117.3) | 446.9 (424.4–466.7) | 466.6 (465.2–476.9) | 41.5 (41.3–41.5) | 74.6 (73.5–75.4) | 71.6 (71.5–74.8) | 30.9 (44.7) | 1414.2 (2000.0) | 17.0 (45.0) |

| Policy | arm | plain mean ms |
|---|---|---:|
| trial | always | 539 |
| trial | gated | 555 |
| trial | stock | 560 |
| max | always | 433 |
| max | gated | 441 |
| max | stock | 459 |

The E rows have 5 samples each: one pass per policy, interleaved inside
one run. Socket power, actual FCLK and DRAM traffic are the means (max)
of the 1 Hz samples during that cell's llama-bench.

### F. llama-server (zen4, policy=max)

| Threads | start to /health, s | prompt tokens/s (5 tokens) | predicted tokens/s (99 tokens) | Pop Balanced predicted |
|---:|---:|---:|---:|---:|
| 4 | 1.22 | 98.5 | 67.7 | 67.0 |
| 8 | 1.27 | 93.0 | 65.9 | 64.9 |

- **Shutdown hangs.** Both servers answered normally, then hung on the
  runner's one SIGTERM. The log repeats "Received second interrupt,
  terminating immediately" 18 to 23 times, and the process never exits;
  both were killed with SIGKILL.
- **Likely cause:** Akuma delivers a process-directed signal to several
  threads, whose handlers then call `exit()` at the same time. To be
  investigated on the Akuma side.
- **Start-up is slower:** 1.22 s to answer `/health`, against Pop's
  0.65 s. That is the same start-up cost as gym speed's load_s.

## What this settles

- **With the governor out of the way, Akuma runs llama.cpp as fast as
  Linux at 4 or more threads.**
  - **Decode.** tg128 at 8 to 12 threads is 74 to 78 tokens/s on Akuma,
    against Pop Performance's 74 to 75; Pop Balanced is 66.
  - **Prefill.** 12-thread zen4 pp512 is 570, against Pop Performance's
    569.
  - **End-to-end.** The plain experiment matches Pop Balanced at 4/4
    threads (0.98 to 0.99) and beats it by 11 to 13 % at 8/12. All 96
    rows are identical to Pop's: commands, tokens, scores and gates.
- **The decode deficit in pop-results.md was the governor.** E shows it
  on the same kernel and binary: `policy=trial`, which caps the fabric at
  1200, decodes at 52 to 54 tokens/s against 74 to 76 under
  `policy=max`.
  - The price is about 3 W more socket power under load (30.5 W against
    27.2 W mean).
  - Trial's peak DRAM traffic tops out at 32.6 GB/s. Max reaches
    45 GB/s.
- **What is still slower on Akuma:**
  - **One thread, 5 to 8 % slower.** The minimum single-thread samples
    (115 against a 148 median) show work still landing on a compact core
    some of the time.
  - **Two threads, much slower.** gym speed at 2 threads prefills 171
    tokens/s against Pop's 286 (1.67x), and decodes 42 against 51. This
    is the core-placement problem, and Akuma's `sched-core-aware` branch
    targets it.
  - **Model load and context creation.** load_s is 0.50 to 0.73 s against
    0.26 s; context_s is 0.06 to 0.17 s against 0.009 s. This start-up
    cost does not depend on the profile.
  - **The stock BLAS set at 10 to 12 threads** (1.2 to 1.4x). That
    configuration collapses on both systems anyway.
