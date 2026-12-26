# LFM3 decode gap: barrier cost, Akuma vs Linux (yoga7, 2026-12-26 ~02:30-03:25 local)

Same machine (Ryzen AI 7 445), same musl `llama-server` binary (Akuma's, run on Pop through p5's
`ld-musl`), LFM3-1.7B Q4_K_M, `-t 4 -tb 4 -c 4096 -np 1`, two 256-token completions per row,
`GGML_CPU_THREAD_STATS=1` (per-thread compute and barrier time). Harness:
`experiments/affinity/srvstats.sh` (one port per run; the first runs reused one port and talked to a
stale server; those numbers were dropped).

## Memory system: equal

`experiments/affinity/membw.c`, the same static binary on both:

| | Akuma | Linux |
|---|---|---|
| stream read, 4 threads on 2-5 | 63.2 GB/s | 62.8 |
| stream read, 1 thread | 46.5 | 46.3 |
| pointer chase 1 GiB (TLB-miss bound) | 148 ns | 148-157 |
| mmapped model file, warm | 41-42 GB/s | 32-38 |

No faults or eviction during decode: `[PSTATS]` faults only at load, MemFree/Cached flat.

## llama-server, compute threads `-C 3c --cpu-strict 1` (one each on CPUs 2-5)

| process mask (HTTP etc.) | Akuma tok/s | barrier/thread | Linux tok/s | barrier/thread |
|---|---|---|---|---|
| CPU 1 | 14.2-14.9 | 8.5-10.2 s | 45.6-45.9 | 0.35-0.42 s |
| CPU 0 | 17.1-17.6 | 6.6-8.3 s | | |
| CPU 1, `OMP_WAIT_POLICY=active` | 26.8-28.6 | 2.1-4.0 s | | |
| unpinned | 39.6-39.8 | 0.92-0.98 s | 47.5 | 0.18-0.23 s |
| unpinned, `OMP_WAIT_POLICY=passive` | 12.5-12.8 | 10.8-11.5 s | 45.3 | 0.45-0.48 s |
| whole process on 2-5 (earlier setup) | 27.2 | 2.7-2.8 s | 46.5 | 0.28-0.30 s |

`where.sh` confirms placement in the CPU-0 case: master on CPU 2, workers on 3/4/5, the busy HTTP
thread on 0. A single-CPU process mask makes libgomp see 1 available CPU for 4 threads; its manual
says it then throttles the barrier spin, so barriers become futex sleeps. On Linux that costs ~4 %;
on Akuma ~65 %.

## Barrier probe without OpenMP (`experiments/affinity/barprobe.c`)

4 threads self-pinned to CPUs 2-5, 50 000 rounds; overhead = per round minus the work alone.

| work/round | mode | Linux | Akuma |
|---|---|---|---|
| ~9 us | spin | 3.3 us | 4.5 |
| ~9 us | futex (always sleep) | 6.0 | 13.0 |
| ~1 us | spin | 0.45 | 1.7 |
| ~1 us | futex | 3.2 | 14.6 |

Same with the process first masked to CPU 1 then each thread pinning itself: no change, no thread
ever observed off its CPU. So no migration race; the futex round trip itself is 3-5x Linux's.
Akuma `/proc/power` after the run: 293 582 wake-site kicks for ~150 k sleeps.

## No OpenMP, and an IPI-free idle (03:30-04:00)

`/root/build-noomp`: same checkout, same toolchain file, `-DGGML_OPENMP=OFF` (ggml's own threadpool).

| Akuma | OpenMP | no OpenMP |
|---|---|---|
| llama-bench `3c` t4 | 41.8 | 45.7 |
| llama-server unpinned, compute strict 2-5 | 39.7 | 44.7-45.6 |
| same, process on CPU 1 | 14.5 | 39.8-40.2 |
| same, whole process on 2-5 | 27.2 | 30.8-31.0 |
| barrier per thread (unpinned) | 0.93 s | 0.16-0.37 s |

Kernel `idlemwait=1` (akuma 72b32b53: idle `mwait` on the core's own HALTED line, wakes with no IPI),
A/B on one boot: 802 670 silent wakes; idle busy 12.0 vs 11.8 %; barprobe futex 12.5/13.4 vs
13.9/13.4 us; servers 31.2/39.7/45.6 vs 31.2/40.0/45.8 tok/s (OpenMP passive / OpenMP / no OpenMP).
The IPI is not the cost. (A first build with the HALTED flags packed in one cache line kept idle
cores 91 % busy and lost 2-3 tok/s; fixed by padding.)

## Production server switched (04:30)

No-OpenMP llama-bench sweep on Akuma: decode t4 on 2-5 46.9, **t6 one per core 49.9**, t6 free 48.7,
t8 free 48.0, t12 free 14.4 (spinners on SMT siblings); t6 `-C 3f --cpu-strict 1` 49.3. Prefill
pp512: OpenMP t12 264.6; no OpenMP t6 strict 285.6, t8 281 ± 18, t12 265.2, **t11 299.9**.
`experiments/llama-serve/serve-q.sh` now runs `-t 6 -C 3f --cpu-strict 1 -tb 11 -Cb fff
--cpu-strict-batch 0` from the no-OpenMP build. Same 1424-token request: old 199 / 41.3, new
262 / 44.4 tok/s (prefill / decode).

## Linux with and without OpenMP (04:00)

Pop, performance profile, Akuma's musl binaries through p5's loader, llama-bench tg128, same boot:

| placement | Linux no OpenMP | Linux OpenMP | Akuma no OpenMP | Akuma vs Linux (no OpenMP) |
|---|---|---|---|---|
| t4 on 2-5 | 49.66 ± 1.02 | 48.75 ± 0.91 | 46.88 | -5.6 % |
| t6 one per core (0-5) | 50.45 ± 0.65 | 51.47 ± 0.42 | 49.85 | -1.2 % |
| t6 free | 51.54 ± 0.12 | 51.62 ± 0.03 | 48.71 | -5.5 % |
| t8 free | 49.85 ± 2.16 | 49.49 ± 2.86 | 48.01 | -3.7 % |

OpenMP costs Linux nothing; on Akuma it cost 4 tok/s. Best against best: Akuma 49.85 vs Linux 51.6, 3.4 %.
