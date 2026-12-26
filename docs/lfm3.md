# LFM3-1.7B on llama.cpp and Cera

LFM3 is Liquid's hybrid convolution/attention model: 13 short-convolution layers, 5 sliding-window attention
layers and 6 global attention layers. Weights are the publisher's `LFM3-1.7B-Q4_K_M.gguf`, revision
`cd0c74c575b5c416f3011b5b4c298077f26ca8c2`, SHA256
`3793e1e6e2266919d6e015287221b41100175a98eddaba92e111aed3b05c93c4` (fetched by
[experiments/lfm3-fetch.sh](../experiments/lfm3-fetch.sh), never committed).

Measured 2026-12-25 on two machines:

- **pop**, the Ryzen workstation: AMD Ryzen 7 8845HS, 8 cores / 16 threads, all cores the same kind,
  Pop!_OS with Linux 7.2.15.
- **yoga7**: AMD Ryzen AI 7 445, 6 cores / 12 threads. CPUs 0, 1, 6 and 7 are the two full Zen 5 cores
  (4.67 GHz); CPUs 2-5 and 8-11 are four compact Zen 5c cores (3.43 GHz). SMT siblings are n and n+6.
  Radeon 840M (RDNA 3.5) on the same LPDDR5X. Booted either into Akuma or into Pop!_OS with Linux 7.3.9.

Every speed number is a median of runs 1-3 (run 0 is a warm-up), in tokens per second. Each row's two numbers
are two separate passes over the whole matrix. The synthetic workload is the same for both engines: 128-token
prefill of fixed token IDs, then 32 greedy decode steps, 512-token context. Load is backend init plus model
open, on a warm page cache.

## Results in short

| Best configuration | Prefill | Decode | Model load |
|---|---:|---:|---:|
| yoga7, Akuma, llama.cpp, 12 threads | 298 / 300 | 46.1 / 46.8 | 0.75 s |
| yoga7, Linux Performance, llama.cpp, 8 threads | 284 / 283 | 41.6 / 41.6 | 0.40 s |
| yoga7, Linux, llama.cpp b13710 on the Radeon 840M (Vulkan) | 697 (pp512) | 66.0 | – |

- llama.cpp beats Cera on every axis on all three systems: 2.5-2.7x at single-thread decode, 8-22 % at best
  decode, 15-33 % at best prefill and 2-4x at model load.
- With identical binaries on the same yoga7, against Linux at its Performance profile, Akuma decodes llama.cpp
  10-19 % faster at 4-12 threads (Cera: level at 4 threads, 9-11 % faster at 8-12), matches llama.cpp
  prefill, is 10-17 % slower at Cera prefill, and takes about twice as long to load the model.
- The integrated GPU gives 2.2x the best CPU prefill and 1.5x its decode. 66 tok/s on a 1.02 GiB model means
  the GPU streams at least ~70 GB/s, so CPU decode (~50 GB/s) is not at the memory-bandwidth limit.
- More threads than CPUs collapses Cera's decode by about 10x on both kernels; spin-waiting workers. Not an
  Akuma issue, and not a configuration worth supporting.
- Placement: one worker per physical core beats putting two on SMT siblings of the faster cores, on both
  kernels.

## Pop: clean sets

Two passes on an idle machine (load ~1 at the start), llama.cpp 7c3a2127f built locally, Cera adapter
593a77cc. Evidence: [pop/lfm3-pop-clean.2TGcJJ](../evidence/lfm3/pop/lfm3-pop-clean.2TGcJJ) and
[pop/lfm3-pop-clean.T2ILXm](../evidence/lfm3/pop/lfm3-pop-clean.T2ILXm).

| Engine, threads | Prefill | Decode | Load (s) |
|---|---:|---:|---:|
| llama.cpp 1 | 60 / 61 | 25.4 / 26.1 | 0.76 / 0.79 |
| llama.cpp 4 | 187 / 218 | 36.6 / 38.8 | 1.00 / 0.81 |
| llama.cpp 8 | 345 / 364 | 39.0 / 39.7 | 0.86 / 0.83 |
| llama.cpp 16 | 334 / 365 | 35.8 / 37.7 | 0.85 / 0.82 |
| Cera 1 | 58 / 67 | 9.2 / 9.8 | 2.21 / 2.05 |
| Cera 4 | 195 / 203 | 29.8 / 30.0 | 1.78 / 1.74 |
| Cera 8 | 284 / 293 | 36.0 / 36.9 | 1.77 / 1.74 |
| Cera 16 | 273 / 294 | 33.3 / 36.0 | 1.77 / 1.75 |

Discarded, kept as evidence: GLM's first table (14:06-14:08, run while the Akuma merge gate loaded the box to
~6), and three later passes. `bVgieH` and `omNvTZ` overlapped each other at 8-16 threads, so decode fell to
~1 tok/s. `2lEaD3` ran beside a `git log -S` and the repack it started, so it reads 10-20 % low at 8-16
threads. GLM's earlier claim that Cera edges llama.cpp at 8 threads came from the loaded run and did not
reproduce.

Oversubscribed, more threads than the 16 CPUs
([pop/lfm3-pop-oversub.fYSUdM](../evidence/lfm3/pop/lfm3-pop-oversub.fYSUdM)):

| Engine, threads | Prefill | Decode |
|---|---:|---:|
| llama.cpp 24 | 359 | 24.7 |
| llama.cpp 32 | 326 | 22.2 |
| Cera 24 | 293 | 3.8 |
| Cera 32 | 262 | 3.0 |

## yoga7: Akuma against Linux, identical binaries

The gym binary (musl, built on Akuma), Alpine's llama.cpp 1.1.1 under `/root/llama-root` with the zen4 CPU
plugin, the static musl Cera adapter and the model all live on Akuma's root partition (p5). The Linux runs
execute those same files in a chroot of p5. Thread counts stop at 12, the CPU count.

- **Akuma**: kernel 096c2544, herd entry 0. powersaved `policy=auto` logged `ac=1: policy max` for that boot:
  `fclk_max=2000` and `epp=0` on all 12 cores. So Akuma ran at its maximum-performance profile.
- **Linux Balanced**: governor `powersave`, EPP `balance_performance` (Pop's default).
- **Linux Performance**: `system76-power profile performance`, governor and EPP `performance`, boost on.

| Engine, threads | Akuma prefill | Linux Perf. prefill | Linux Bal. prefill | Akuma decode | Linux Perf. decode | Linux Bal. decode |
|---|---:|---:|---:|---:|---:|---:|
| llama.cpp 1 | 65 / 66 | 67 / 67 | 67 / 68 | 28.3 / 28.7 | 29.9 / 30.1 | 29.3 / 29.8 |
| llama.cpp 4 | 193 / 195 | 197 / 197 | 198 / 208 | 45.0 / 45.6 | 41.2 / 41.2 | 41.1 / 49.3 |
| llama.cpp 8 | 280 / 290 | 284 / 283 | 276 / 288 | 46.3 / 45.7 | 41.6 / 41.6 | 41.6 / 42.7 |
| llama.cpp 12 | 298 / 300 | 293 / 291 | 275 / 299 | 46.1 / 46.8 | 38.7 / 39.4 | 37.8 / 38.9 |
| Cera 1 | 59 / 61 | 72 / 72 | 70 / 69 | 10.8 / 11.0 | 12.1 / 12.0 | 11.7 / 11.7 |
| Cera 4 | 165 / 159 | 186 / 187 | 182 / 186 | 30.3 / 30.5 | 30.2 / 30.4 | 29.5 / 32.4 |
| Cera 8 | 221 / 220 | 243 / 244 | 230 / 226 | 38.1 / 37.9 | 35.1 / 35.0 | 34.3 / 33.2 |
| Cera 12 | 226 / 225 | 251 / 253 | 232 / 255 | 38.3 / 37.4 | 34.0 / 34.0 | 30.9 / 32.9 |

Model load: llama.cpp 0.75 s on Akuma against 0.40 s on Linux; Cera 1.93-2.27 s against 1.41-1.74 s. The one
1.39 s Akuma llama.cpp load was the first row after boot.

Evidence: [yoga/lfm3-yoga-akuma.*](../evidence/lfm3/yoga), `lfm3-yoga-linux.*` (Balanced) and
`lfm3-yoga-linux-max.*` (Performance), with the driver scripts and logs beside them.

Readings:

- Linux Balanced's 49.3 tok/s at llama.cpp 4 threads did not repeat (41.1 in the other pass, 41.2 in both
  Performance passes). It is the placement effect below: that pass happened to get one worker per core.
- Cera's prefill gap on Akuma is largest at one thread (17 % against Linux Performance). One thread involves no scheduling, so the
  candidates are core clocks, page faults on the mapped weights and AVX-512 state handling. It is the first
  lead for Akuma work, with the model load time the second.
- Akuma's `/proc/loadavg` reads 0 at all times, so it cannot show competing load; the Akuma runs were the only
  workload apart from the herdr console.

At 16 threads on the 12-CPU yoga7, Akuma gives llama.cpp 23.9 / 24.2 decode and Cera 3.3 / 3.3 (the same
oversubscription collapse as on pop); not measured under Linux.

### Cera's pinning (Linux)

Cera pins its workers with `sched_setaffinity` only when sysfs shows cores of different speeds
(`cpu_capacity`, else `cpufreq/cpuinfo_max_freq`). It does on the yoga7 under Linux. It never does on pop
(all cores equal) or on Akuma (no `/sys/devices/system/cpu`). llama.cpp never pins unless given a CPU mask,
and gym passes none. `CERA_PIN=0` under Linux Balanced, one pass
([yoga/lfm3-yoga-linux-nopin.JgkdfE](../evidence/lfm3/yoga/lfm3-yoga-linux-nopin.JgkdfE)):

| Cera threads | Prefill pinned / unpinned | Decode pinned / unpinned |
|---|---:|---:|
| 1 | 70 / 70 | 11.7 / 11.5 |
| 4 | 184 / 175 | 31.0 / 28.9 |
| 8 | 228 / 208 | 33.8 / 31.3 |
| 12 | 244 / 214 | 31.9 / 29.9 |

(Pinned columns are the mean of the two Balanced passes.)

### Placement by hand, 4 threads

[pin.c](../evidence/lfm3/yoga/pin.c) sets the affinity of the whole process tree before exec (Akuma's
threads inherit the mask, `akuma-sched-amd64` `platform.rs`). Masks: `c3` is CPUs 0, 1, 6, 7 (both full
cores with their SMT siblings); `3c` is CPUs 2-5 (four compact cores, one thread each). Each cell is the mean
of two passes' medians; Linux under Performance, Akuma at `policy max`.

| Placement | Akuma llama.cpp prefill / decode | Linux llama.cpp prefill / decode | Akuma Cera prefill / decode | Linux Cera prefill / decode |
|---|---:|---:|---:|---:|
| full cores + siblings (`c3`) | 142 / 41.6 | 145 / 39.2 | 124 / 22.7 | 142 / 24.3 |
| compact cores, 1 thread each (`3c`) | 189 / 43.8 | 195 / 48.5 | 153 / 30.2 | 177 / 32.1 |
| unpinned | 195 / 45.4 | 197 / 41.2 | 166 / 30.5 | 186 / 30.4 |

Two workers on SMT siblings cost more than the faster cores give back. Akuma's unpinned placement already
matches its best pinned one, so exposing topology to applications would gain little there. On Linux one worker
per compact core is the best llama.cpp configuration measured (48.5).

## yoga7: the integrated GPU

The official llama.cpp b13710 Vulkan release, under Linux Performance, RADV on the Radeon 840M
(`gfx1153`, shared memory, cooperative-matrix support). Same binary for both rows; `-dev none` keeps the CPU
row entirely on the CPU. Output: [gpu/llama-bench-b13710.md](../evidence/lfm3/gpu/llama-bench-b13710.md).

| llama-bench b13710 | pp512 | pp2048 | tg128 |
|---|---:|---:|---:|
| CPU, 8 threads | 311 | 303 | 43.2 |
| CPU, 12 threads | 320 | 310 | 41.3 |
| Radeon 840M, all layers | 697 | 685 | 66.0 |

Power was not measured. Akuma has no GPU driver, so this is a Linux-only number: the size of the gain a
compute path on Akuma could reach.

### The same files on Akuma's CPU (2026-12-26)

Run on Akuma, with llama.cpp `build-noomp` and `serve-q.sh`'s settings: prefill on 11 threads, decode on 6 pinned
threads, memory fabric at its top clock. Output:
[yoga/cpu-akuma-2026-12-26/](../evidence/lfm3/yoga/cpu-akuma-2026-12-26). It also has the same runs under the
trial governor (decode 32-34) and with no governor (decode 11).

| pp512 / tg128 | Q4_K_M | Q4_0 (requant) | QAD-Q4_0 |
|---|---:|---:|---:|
| Akuma CPU | 317 / 50.4 | 286 / 54.7 | 284 / 54.4 |
| Linux, Vulkan on the 840M | 695 / 65.9 | 902 / 69.5 | - |

Against Akuma's CPU, the GPU gives:

- On Q4_K_M: 2.2x the prefill and 1.3x the decode.
- On Q4_0: 3.2x the prefill and 1.27x the decode.

### HRX (2026-12-26)

llama.cpp's HRX backend (AMD's HRX runtime v0.2.0 and the Loom JIT: no Vulkan, Mesa or ROCm, only `/dev/kfd`
and the render node) needed a three-line patch to accept `gfx1153`, now on the fork's `akuma` branch
(877d0cb3c). Same machine and flags, A/B/A in one boot. Output: [gpu/hrx-2026-12-26/](../evidence/lfm3/gpu/hrx-2026-12-26).

| llama-bench, 840M, all layers | pp512 | pp2048 | tg128 |
|---|---:|---:|---:|
| Vulkan b13710 | 695 | 688 | 65.9 |
| HRX (akuma 877d0cb3c) | 134 | 127 | 31.3 |
| Vulkan b13710 again | 697 | 684 | 66.8 |

HRX is correct (greedy text matches the CPU for ~30 tokens, then both stay fluent) but runs at 19% of Vulkan's
prefill and 47% of its decode. Its whole run uses 17 distinct ioctls; the steady state is `AMDKFD_IOC_WAIT_EVENTS`,
6633 calls for 80 tokens, so the CPU waits on the GPU many times per token.

## A tool-calling task for scale

To set a reference for a small research task with tool calls, GLM-5.3-Flash (z.ai) ran under `meow.py` with
one bash tool, prompt "I want you to find me a download link for netbsd for the current platform". The
workstation was the platform, inside `bwrap`: read-only root, empty `/home` and `/tmp`, network allowed.
`meow.py` was patched to log every request and response as JSONL
([agent-netbsd/](../evidence/lfm3/agent-netbsd)). The key reached only the agent process's environment and is
in no log. A tool command could still have read it from `/proc`; a later run should pass it in a way the tool
cannot reach.

It found the amd64 port and release 11.1 and verified three image links by HEAD (200 and a size), e.g.
`https://cdn.netbsd.org/pub/NetBSD/images/11.1/NetBSD-11.1-amd64.iso` (692,914,176 bytes).

| Measure | Value |
|---|---:|
| Wall time | 130 s (109 s waiting on the model) |
| Requests | 20 (23 bash calls) |
| Prompt tokens | 71,726 (28,096 served from the provider's cache) |
| Output tokens | 8,221 (5,121 of them reasoning) |
| Final prompt | 10,110 tokens |

The provider's cache hit on turns 15-19 only (85-90 %), not on turns 1-14 or on the final turn. With a perfect
prefix cache, only 4,000 prompt tokens would ever need prefill. Replaying the same token counts at this
model's best yoga7 rates (an upper bound: a 1.7B model would not do this task as well):

| Where | Prefill | Decode | With tools |
|---|---:|---:|---:|
| GPU, no cache | 104 s | 125 s | ~4.2 min |
| GPU, perfect cache | 6 s | 125 s | ~2.5 min |
| Akuma CPU, no cache | 239 s | 177 s | ~7.3 min |
| Akuma CPU, perfect cache | 13 s | 177 s | ~3.5 min |

For agent loops, prefix caching matters more than raw prefill speed, and decode (62 % reasoning here)
dominates once caching works.

## The gym tasks through meow on Akuma's own llama.cpp

llama.cpp built natively on Akuma on the yoga7 (our fork's `akuma` branch: upstream `7c3a2127f` plus a CMake
toolchain file, because Akuma reports `uname -s` "Akuma" and CMake took none of its Linux branches). Build:
configure 3 s, build 394 s at `-j 12`, with a stopgap for a kernel bug found on the way (make slept in `pselect6`
beside zombie children; SIGCHLD sent by hand every 2 s let it finish).

`llama-bench`, 8 / 12 threads, against the Linux CPU rows of the GPU section (b13710 on Pop):

| | pp512 | pp2048 | tg128 |
|---|---|---|---|
| Akuma native, 8 threads | 301 | 295 | 45.7 |
| Linux, 8 threads | 311 | 303 | 43.2 |
| Akuma native, 12 threads | 291 | 280 | 45.1 |
| Linux, 12 threads | 320 | 310 | 41.3 |

Akuma's `[PSTATS]` for the run show nothing abnormal: 15-27k `futex` per worker in 65 s (~100 ms in the kernel each,
the threadpool's sleep between graphs) and 243k page faults on the main thread (the 1 GiB model, one per 4 KiB page,
~4.5 us each with BKL wait), which is the likely cause of Akuma's slower model load (0.75 s vs 0.40 s).

Then the 16 gym tasks (`experiments/tasks`, `fixtures.sh`) as an agent loop: meow.py, in a bwrap sandbox per task
with the task's `/testbed`, against that `llama-server` (`-t 8 -c 32768 -np 1 --jinja`, LFM3 1.7B Q4_K_M), from the
workstation over the yoga's wifi. Scored by the task's own `tests/test.sh` on the output of the agent's **last**
bash command (no command = `SKIP`); "any" re-scores every command's output. Two conditions: meow as it is (no
system message; the tool definition reaches the model through the template's `tools`), and a 125-word system
prompt (`evidence/lfm3/tbench-meow/system.txt`: work in /testbed, make the last command print exactly the answer,
stop when done, answer in text when asked not to run anything). 2 passes, condition order alternated, 64 runs.

| | no system prompt | system prompt |
|---|---|---|
| pass (last command) | 27/32 | 28/32 |
| pass (any command) | 30/32 | 30/32 |
| wall, all 32 runs | 13.3 min | **8.6 min** |
| median wall per task | 12 s | 7 s |
| requests / bash calls | 93 / 61 | 92 / 60 |
| output tokens | 31,389 | **19,632** |
| prompt tokens from cache | 92.5% | 93.4% |
| decode / prefill time | 728 s / 30 s | 454 s / 22 s |

- The system prompt does not change what gets solved; it cuts output tokens 37% and wall time 35%. Nearly all of
  that is reasoning the model no longer spends.
- **Decode is 95% of model time.** With 92-93% of prompt tokens served from the cache (the system prompt too,
  across tasks), prefill is 4%. On this workload decode speed and reasoning length set the wall time, not prefill.
- The failures are interpretation, not ability: ic-0 (the check counts `/testbed` itself: 6, the model says 5)
  failed 3 of 4; ic-19 failed when the model printed the match without `grep -n`'s line number. "Any" is 30/32 in
  both conditions.
- In the server the same build decodes at 40-41 tok/s at ~2k context, against 45.7 in `llama-bench tg128`; the
  request path and where to time it are in [llama-request-path.md](llama-request-path.md).

Evidence: `evidence/lfm3/tbench-meow/` (driver `run.py`, `system.txt`, the meow patch, every run's
`requests.jsonl` and transcript, `rows.jsonl`, the smoke test, the build and llama-bench record). Run note:
[runs/20261225T163700Z-lfm3-tbench-meow-akuma.md](runs/20261225T163700Z-lfm3-tbench-meow-akuma.md).

## Reproduce

On a Linux build host (pop):

```sh
# llama.cpp at 7c3a2127f, stock headers and libraries, native CPU
cmake -S ../llama.cpp -B runs/llama-build -DCMAKE_BUILD_TYPE=Release
cmake --build runs/llama-build --target llama llama-perplexity -j 4
export LLAMA_DIR=$PWD/../llama.cpp LLAMA_LIB=$PWD/runs/llama-build/bin
export LD_LIBRARY_PATH=$LLAMA_LIB
cargo build --locked --release --features probe
bash experiments/lfm3-fetch.sh runs/models/LFM3-1.7B-Q4_K_M.gguf
bash experiments/lfm3-build-cera.sh          # prints the GYM_CERA_BIN export
export GYM_CERA_BIN=...
bash experiments/lfm3-bench.sh pop-clean runs/models/LFM3-1.7B-Q4_K_M.gguf both
```

Run nothing else at the same time, not even a second pass: two overlapping passes at 8-16 threads collapse
each other's decode.

On the yoga7:

1. Build the Cera adapter static for musl on the build host
   (`CERA_TARGET=x86_64-unknown-linux-musl bash experiments/lfm3-build-cera.sh`) and copy it to
   `runs/gym-cera` in the yoga7 checkout. Copy the model too. For files of that size, boot the yoga7 into
   Pop!_OS and copy there; Akuma's wifi moves ~1.6 MB/s.
2. On Akuma, build gym in the checkout (`experiments/akuma-build.sh`; it needs the v1.1.1 headers under
   `runs/headers`, see [akuma.md](akuma.md)). `record.sh` reads `git rev-parse HEAD`, so the checkout must be a
   git repository owned by root.
3. Akuma: `source experiments/akuma-env.sh`, then
   `GYM_CERA_BIN=$PWD/runs/gym-cera GYM_BENCH_THREADS="1 4 8 12" bash experiments/lfm3-bench.sh yoga-akuma <model> both`.
   The final jq summary fails (Akuma has no jq, exit 127); the JSONL rows are complete, so summarize on the host.
4. Linux on the same binaries: boot Pop!_OS, mount p5 at `/mnt/p5`, `mount --rbind` `/proc`, `/sys` and `/dev`
   into it, and run the same command under `chroot /mnt/p5`. Akuma ignores execute bits and Linux does not, so
   several of p5's `/bin` tools are not executable under the chroot. Put busybox applet links first on `PATH`
   (`/bin/busybox --install -s runs/bbin; export PATH=$PWD/runs/bbin:$PATH`). The driver scripts used are in
   [evidence/lfm3/yoga](../evidence/lfm3/yoga).

The yoga7 checkout was this tree before its commit, unpacked from a tarball (SHA256 9dce51a5...) and
committed locally as 82144b07 so `record.sh` could run. That hash appears in the yoga7 run notes and exists
only on the device.

## Correctness

Harness: `gym speed --backend ...` and `gym infer --backend ...` run both
engines through one shared greedy loop, tie-break on the lowest token ID,
512-token context, no chat template, teacher-forced NLL on the full prompt
plus 32 greedy steps. Fixed prompts live in
[experiments/lfm3-prompts.txt](../experiments/lfm3-prompts.txt).

Determinism. Every engine produced identical decode IDs across its 4 in-process
runs and across 1, 4, 8 and 16 threads. llama.cpp repeats
`261,167,105,119,...`; Cera repeats `261,167,105,132,...` on the synthetic
128-token prefill benchmark. Stability is per engine; the engines disagree
with each other (below), so only within-engine determinism is established.

Log-likelihood on the four fixed prompts, 4 threads, on pop (notes under
`docs/runs/*lfm3-pop-*-correctness*`, rows in
[evidence/lfm3/glm-early](../evidence/lfm3/glm-early)):

| Prompt | llama NLL | llama PPL | Cera NLL | Cera PPL | greedy match |
|---|---:|---:|---:|---:|---|
| water cycle | 30.62 | 16.18 | 32.16 | 18.61 | diverges at step 8 |
| hidden files | 50.69 | 100.31 | 51.91 | 112.04 | diverges at step 9 |
| EN→FR | 64.33 | 72.85 | 62.05 | 62.61 | identical 32/32 |
| station story | 930.33 | 33.92 | 924.78 | 33.21 | diverges at step 21 |

Independent check: llama.cpp's own `llama-perplexity` over the same text
repeated to 4,298 tokens reports PPL 2.2500 ± 0.09876 (8 threads, 512-token
context). This confirms the model decodes sanely at longer context; it is a
repetition-heavy fixture, so the absolute value is not comparable to corpus
perplexities.

Divergence analysis. Cera agrees with llama.cpp token-for-token early, then
switches where the runner-up is close: the deciding top-1 margin is 0.08
(case 1), 0.25 (case 2) and 0.07-0.18 around case 4's switch. Per-step margin
differences before the switch stay under ~0.44 logits. Both engines read the
same Q4_K_M file with different native kernels and accumulation orders, so
small logit differences flip near-ties. Case 3 agreeing for all 32 steps and
both engines reproducing their own outputs exactly suggests the LFM3 graph
(hybrid conv/attention, sliding window) is implemented coherently in Cera;
the disagreement is numeric, not architectural. Treat cross-engine
token-for-token agreement as NOT established for Q4_K_M.

Command-task evaluation: `gym experiment` with LFM3 aborts with
"Error: expected Qwen3.5-0.8B" because the pilot hardcodes the Qwen3.5-0.8B
width (1024) and layer layout. Recorded as an abstention
([glm-early/lfm3-tasks-attempt.jsonl](../evidence/lfm3/glm-early/lfm3-tasks-attempt.jsonl)), not a task
failure.

## What Cera 0.7.6 supports and lacks for LFM3

Licence: dual MIT / Apache-2.0 (`LICENSE-MIT`, `LICENSE-APACHE` in the Cera
tree). Revision pinned at
593a77cc4325920b2a37d76e0b5c132aca14aa72.

Supports:

- Native `lfm3` dispatch on `general.architecture`, with the LFM2/2.5
  hybrid graph plus LFM3 additions: per-head gates, sandwich norms,
  sliding-window rotations read from GGUF metadata, optional routed experts
  (cera/src/model/lfm2.rs).
- Quantized block layouts Q4_0, Q4_1, Q8_0, Q4_K_M, Q5_K, Q6_K with native
  SIMD kernels; Q4_K_M works with the publisher GGUF used here.
- Sliding-window attention state and short-conv state inside
  `InferenceState`, with explicit `clear_for_reuse()` between trials
  (cera/src/kv_cache.rs).
- Session management, KV prefix caching (memory and disk tiers keyed by
  model path plus cache mode), sampler, grammar constraints, tracing
  instrumentation.

Lacks or unverified here:

- LFM3 vision/audio paths are not exercised; we only run text.
- No independent perplexity tool; the NLL check comes from Gym's harness.
- The adapter uses the low-level model API, so Cera's chat template and
  session APIs are untested in this comparison.
- GPU backends (Metal, wgpu, Hexagon, XDNA) are out of scope; we pinned the
  CPU backend.

## Open problems

1. Cross-engine agreement for greedy Q4_K_M decode is not established; near-tie flips start at step 8-21. Try
   f16/f32 weights or a shared reference logit dump to separate kernel error from quantization noise.
2. Gym's own command-task pilot still cannot run LFM3 (fixed Qwen geometry). The meow agent loop over the same
   tasks (above) judges the model on them in the meantime; the tasks are too short to exercise long contexts.
3. Akuma: Cera's prefill is 10-17 % behind Linux on the same binary, worst at one thread, and model load takes
   about twice as long for both engines. Both are kernel-side leads.
4. The yoga7's CPU decode (~50 GB/s of weights) is below what its GPU reaches on the same memory (~70 GB/s).
   A STREAM-style bandwidth measurement would size the remaining CPU headroom.
5. The llama.cpp versions differ between pop (7c3a2127f) and the yoga7 (Alpine 1.1.1, and the b13710 release
   for the GPU rows), so pop-against-yoga7 llama.cpp rows are not a same-binary comparison. Akuma against
   Linux on the yoga7 is.
6. Cera's single-thread decode is 2.5-2.7x slower than llama.cpp's on every system; it is Cera's own path and
   the first target if Cera becomes the engine to build on.
7. Compaction for long agent sessions ([context-budget.md](context-budget.md)): foreground summary in meow
   against the two-slot background flow (summary on the idle slot while the tool runs, compacted base prefilled
   on the spare slot, the next turn appends the last tool call and result). Measured on the NetBSD research task.
8. Compare with vLLM on Linux: the same driver against its OpenAI endpoint, where automatic prefix caching
   (block hashing, no slots) should do much of the two-slot flow by itself. First check that vLLM supports LFM3
   and that prefix caching works for its hybrid conv/attention layers; it loads safetensors, not GGUF, so the
   quantization will differ.
9. Wandering on open-ended tasks: on the NetBSD download task LFM3 either reads the homepage's download table and
   answers in 70-111 s, or browses the mirror tree until the 40-request cap; it never verifies a link (GLM-5.3-Flash
   checked each with a HEAD request, 129 s). Candidates once the compaction comparison is done: a prompt that says
   where to start and to verify before answering. The prompt is held fixed until then.

## Bench-script validation

`bash experiments/lfm3-bench.sh popcheck <model> cera` with `GYM_BENCH_THREADS="1 4"` completed on pop: model
hash verified, four speed rows recorded through record.sh, TSV aggregated by jq, exit zero
([glm-early/lfm3-popcheck.w1cDvs](../evidence/lfm3/glm-early/lfm3-popcheck.w1cDvs), notes under
`docs/runs/*popcheck*`).
