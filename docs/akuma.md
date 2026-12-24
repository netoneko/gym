# Running Gym on the Yoga 7

The checkout lives at /src/github.com/netoneko/gym. These commands target
Akuma amd64 with the existing Alpine runtime under /root/llama-root and
the system box binary at /bin/box. Run from the checkout. Keep the machine
awake and limit concurrent benchmarks.

## Build and provenance

The device already has Cargo, rustc, gcc, Bash and Alpine llama.cpp
1.1.1 with ggml 1.2.0. Gym compiles its Rust code and C ABI shim on-device.
The shared inference engine comes from the installed package. Match its
headers exactly. On a build host with the stock llama.cpp checkout, export
the headers from v1.1.1 (1579b02545274244eb159d204218d8dfab37baf0).

```bash
git -C ../llama.cpp archive v1.1.1 include ggml/include |
  ssh -p 2222 "$AKUMA" 'cd /src/github.com/netoneko/gym && mkdir -p runs/headers && tar -C runs/headers -xf -'
```

On Akuma, use the active checkout and a Bash shell. The environment script
prepares local library links and explicitly loads only libggml-cpu-zen4.so,
the AVX-512 build. That needs Akuma d9733f62 or later, which enables AVX-512
state (see AVX-512 below). On an older kernel export
GYM_CPU_BACKEND=/root/llama-root/usr/lib/libggml-cpu-haswell.so before
sourcing, or the first AVX-512 instruction kills the process. It does not change system
packages. The headers and local links live under ignored runs/, so preserve
that directory or re-stage them before rebuilding.

```bash
bash experiments/akuma-build.sh
source experiments/akuma-env.sh
sh fetch.sh
bash experiments/record.sh probe probe q.gguf 'List active boxes.' > runs/probe.jsonl
wc -l runs/probe.jsonl
for threads in 1 2 4 6 8 10 12; do
  bash experiments/record.sh "speed-$threads" speed q.gguf "$threads" > "runs/speed-$threads.jsonl" || break
done
```

The probe should produce 72 rows. The synthetic CPU test bypasses chat
formatting, HTTP, activation hooks and shell execution. In a new process
per thread count, time backend init plus model open and separately context
creation. Plugin loading precedes the timer. File-backed weights can page
in later. These are warm filesystem measurements, not cold boot times.
Each pass clears memory, processes 128 token IDs (42 through 169), then
runs 32 sequential one-token steps including a greedy vocabulary scan.
The 512-token context and batch sizes stay fixed. Run 0 warms up. Report
medians of runs 1 through 3, plus all raw observations. On a host with jq
use `jq -scf experiments/speed.jq runs/speed-*.jsonl`.

## Shell benchmark

```bash
bash experiments/record.sh examples experiment q.gguf experiments/tasks examples > runs/examples.jsonl
cat runs/examples.jsonl
# After reviewing model commands
bash experiments/record.sh grade akuma-grade runs/examples.jsonl > runs/graded.jsonl
box ps
```

For the no-examples condition omit the final examples argument and use
distinct output paths and labels. Each task has three first commands,
stock, always steered and gated. Use `jq -scf experiments/summary.jq`
with the scored file on the analysis host. The reported times are
inference only. For replay, timings belong to the original predictions.

Each reviewed action gets a fresh Akuma system box with a separate root.
Bash runs with no startup files. The available utilities come from the
Yoga's BusyBox build. The command is passed as a positional argument to
a fixed script and never evaluated by the parent shell. Capture output
inside the box because parent redirection can miss child output. Close
the box before inspecting its testbed. Use a second clean box for trusted
verification. Require reference success and empty failure on each task.
Compare file contents and directory structure against the oracle. Special
files and symlinks are unsupported. The four no-action controls are
text-only. This adapter is for reviewed fixtures and commands. An Akuma
root redirect does not guarantee complete network or syscall isolation.
Do not run arbitrary untrusted workloads here.

## Run records

Use experiments/record.sh for each benchmark. It writes a Markdown record
to docs/runs/ and stores stdout and stderr separately under runs/. Direct
CLI calls bypass the wrapper. Keep the generated notes, selected JSONL
evidence and interpreted results in Git. For retries use the [recovery
protocol](recovery.md) with akuma-grade for both grading stages.

## Bring-up log, 2026-12-24

- On Akuma d054c8e3 the initial native build completed with Rust 1.100.1.
  At 563aed4 both the default build (5 tests) and probe build (9 tests)
  passed. The AVX2 choice refers to plugin selection. The
  binary itself links dynamically to the installed llama.cpp libraries.
- The preliminary SmolLM2-135M-Instruct Q8_0 four-thread smoke run measured
  731.26 prefill and 125.99 decode tokens/s (warm medians). This checked
  the harness before Qwen arrived. It is not a Qwen estimate.
- Regraded the 48 archived example predictions with Bash on Linux and
  Akuma. Linux passed 3/12 stock, 4/12 always, 4/12 gated. Akuma passed
  4/12, 5/12 and 5/12 respectively. The same find -delete command on
  ic-11 succeeded with the Yoga applets. Abstentions remained 3/4, 1/4
  and 3/4. This replay used no model inference.
- The initial single-stream transfer was slow. A ranged download was
  assembled and checked against the pinned hash before use. Transfer
  time is excluded from inference measurements.

## Native Qwen measurements

Model Qwen3.5-0.8B Q4_K_M, SHA256
`bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517`.
The 532,517,120-byte GGUF remains in the Yoga checkout. Activation capture
returned 72 rows. All [raw measurements](../evidence/akuma/) use the
Ryzen AI 7 445 CPU except the explicitly named Linux replay.

| Threads | Model open (s) | Context (s) | Prompt tokens/s | Decode tokens/s |
|---:|---:|---:|---:|---:|
| 1 | 0.69 | 0.08 | 130.38 | 40.80 |
| 2 | 0.49 | 0.06 | 202.19 | 40.05 |
| 4 | 0.49 | 0.06 | 280.66 | 46.90 |
| 6 | 0.49 | 0.06 | 366.91 | 47.95 |
| 8 | 0.60 | 0.08 | 469.88 | 48.67 |
| 10 | 0.62 | 0.09 | 459.36 | 48.92 |
| 12 | 0.61 | 0.07 | 491.20 | 49.68 |

The fastest measured medians were at 12 threads. Eight threads came
within 5% on prefill and 3% on decode. At eight threads, 128 prompt
tokens plus 32 decode steps took about 930 ms using the sum of medians.
The same work at four threads took about 1,138 ms. Most of that improvement
came from prompt processing. For a laptop, compare 8 prefill and 4 decode
threads against 12/12 before changing defaults. This sweep used equal
thread counts for both phases, increased them in order, and did not
measure battery use or control thermals. Avoid interpreting small differences
as repeatable wins. Nothing here measures end-to-end HTTP throughput.

## Fresh Bash runs

The fresh experiment uses Bash 5.3.9 and BusyBox 1.37.0 utilities in
native Akuma boxes. It uses four inference threads, including the separate
routing pass for the gated condition. The model and CLI run on the parent
Akuma system. Each scored fixture launches both an action box and a
verification box. Oracle and empty controls use the same lifecycle. The
shell runs for only the action tasks. No-action predictions are scored
as text. Compare these runs internally. Prompt wording, runtime version,
hardware and applets all differ from the initial Linux study.

An initial examples grading run stopped after 15 rows when a bare
`bash` command waited for input. Its [failed attempt](runs/20261224T164130Z-grade-examples-7089.md)
is logged and excluded. At d5d680e the inner Bash receives a real empty
input file even when box open reattaches the console. We restarted
grading from row one with the same predictions. A bare shell then
exited successfully with empty output and failed the task check.

| Prompt | Steering | Shell tasks /12 | Correct skips /4 | Mean inference ms |
|---|---|---:|---:|---:|
| Examples | Stock | 4 | 3 | 566 |
| Examples | Always | 5 | 2 | 625 |
| Examples | Gated | 5 | 3 | 968 |
| Plain | Stock | 6 | 2 | 607 |
| Plain | Always | 6 | 2 | 583 |
| Plain | Gated | 6 | 3 | 780 |

Plain stock is the simplest starting point. All plain arms solved exactly
the same six shell cases. Gating correctly abstained on one additional
no-action request at an extra 173 ms per request on average. The four
demonstrations did not improve shell completion here. These are 16
development prompts with one greedy attempt each, not a general ranking.

The native grader completed 48 rows per prompt condition. All reference
solutions passed and empty fixtures failed. After grading, box ps showed
no active boxes. See the [run records](runs/) and
[scored outputs](../evidence/akuma/). The notes identify the generating
commit and executable hash. For a next performance experiment, measure
a resident process with split thread settings and repeated prompts.
The gating implementation then ran prompt processing twice. It no longer
does (Inference optimizations below).

## AVX-512, 2026-12-24

Akuma advertised AVX-512 in cpuid while XCR0 left its state off (0x7), so
ggml's zen4 plugin died on its first zmm instruction. The probe exited 139
with no output and a ring-3 invalid opcode in the kernel log
([run](runs/20261224T172519Z-avx512-zen4-repro-17876.md)). Akuma branch
amd64-avx512-state, commit d9733f62, enables the state (XCR0 0xe7, a
2,432-byte xsave image) and carries it across switches and signals. The
kernel was built on the Yoga with the unpinned rustc 1.101.0-nightly
(2026-10-05), not Akuma's pinned nightly-2026-09-19. Akuma's
userspace/probes/amd64/avx512probe passed with 24 threads x 200 rounds and
48 threads x 20,000 rounds (15.6 s on 12 CPUs) plus 100 clobbering signals.

The same speed test then completed with the zen4 plugin. Interleaved runs
on the new kernel, two passes of three timed runs each per cell (medians of
six, tokens/s, Qwen3.5-0.8B Q4_K_M):

| Threads | AVX2 prefill | AVX-512 prefill | Change | AVX2 decode | AVX-512 decode | Change |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 100.0 | 143.9 | +44% | 37.0 | 38.3 | +4% |
| 4 | 270.7 | 362.8 | +34% | 46.0 | 44.9 | -2% |
| 8 | 452.7 | 558.7 | +23% | 47.7 | 48.4 | +1% |
| 12 | 375.1 | 500.2 | +33% | 44.6 | 44.9 | +1% |

Prefill gains at every measured count. Decode stays within noise, as a
memory-bound step should. A first single-pass zen4 sweep against the older
AVX2 sweep above (different boot, older kernel) was noisier and showed slower
decode at 1-4 threads; the interleaved table replaces it. The default plugin
is now zen4. Raw rows are in [evidence](../evidence/akuma/) as
`zen4-speed-*` and `cmp-<plugin>-<threads>-<pass>`, with run notes in
[runs](runs/).

Stock llama-server 1.1.1 with every plugin present picks zen4 on its own,
reaches listening about 3 seconds after start and answers completions (45
prompt and 33 generated tokens/s at 4 threads). An apparent load stall seen
first came from the test harness. Its waits used Perl's
select(undef,undef,undef,0.5), and zero-descriptor select returned at once on
Akuma, so each "60 second" wait lasted about 2 seconds and killed the server
mid-load. Akuma's SELECT_NFDS0_NO_SLEEP.md fix (branch select-nfds0-sleep)
makes such waits sleep. It runs on the Yoga since kernel 8bdce2d6, where a
zero-descriptor 300 ms select now takes 0.300 s. On older kernels use sleep,
or poll the server log.

## Stock llama-bench, 2026-12-24

Alpine's llama.cpp 1.1.1 (commit 731c0117) ships llama-bench only as
libllama-bench-impl.so. Source experiments/akuma-llama-bench.sh to link a
main against it and stage one plugin directory per configuration: the stock
set (zen4 CPU plugin plus the BLAS and RPC backends), zen4 alone and haswell
alone. Each directory loads only its own CPU plugin. Kernel 8bdce2d6 (AVX-512
state plus the select fix), the model above (SHA256 bd258782...), llama-bench
defaults: pp512, tg128, five repetitions, batch 2048, ubatch 512, poll 50,
flash attention auto, OPENBLAS_NUM_THREADS unset. The wrapper was staged by
hand in the session scratchpad with the same commands as the script, and the
shell's LD_LIBRARY_PATH put the host's /usr/lib first, so libstdc++ and
libcrypto came from the host Alpine rather than /root/llama-root. ggml,
llama.cpp and OpenBLAS came from /root/llama-root (the host has none). The
script now pins LD_LIBRARY_PATH to the package.

Medians of ten samples (two interleaved passes of five), tokens/s:

| Threads | stock (zen4 + BLAS) pp512 | zen4 pp512 | haswell pp512 | stock tg128 | zen4 tg128 | haswell tg128 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 86.6 | 117.7 | 116.5 | 40.0 | 34.5 | 34.2 |
| 4 | 261.5 | 339.7 | 258.0 | 46.7 | 46.0 | 46.4 |
| 8 | 116.3 | 552.4 | 432.7 | 50.3 | 50.0 | 50.3 |
| 12 | 66.1 | 557.5 | 454.0 | 48.3 | 48.6 | 48.8 |

- AVX-512 speeds up prefill by 32% at 4 threads, 28% at 8 and 23% at 12, as
  in gym's own speed test. At one thread both plugins land near 117 with a
  wide spread (zen4 98 to 152), so that cell shows no difference. Decode is
  the same for both plugins at every thread count.
- The stock configuration is the slowest at prefill. With the BLAS backend
  loaded, ggml hands prefill matrix multiplies to OpenBLAS, which falls from
  262 tokens/s at 4 threads to 116 at 8 and 66 at 12, while ggml's own zen4
  kernels reach 552 to 558. Likely OpenBLAS's thread pool competing with
  ggml's busy-polling workers. Not tested with OPENBLAS_NUM_THREADS=1, which
  gym's akuma-env.sh sets. Decode does not use BLAS and is unchanged.
- Decode peaks near 50 tokens/s at 8 to 11 threads (11 threads 52.9, 12
  threads 46.8 to 48.4, tg64, poll 50 and poll 0 alike), against 33 from
  llama-server earlier at 4 threads.

The 12-thread row comes from a foreground rerun. In the first sweep every
12-thread cell collapsed in all three configurations and both passes:
decode 8.1 to 8.3 tokens/s and zen4 prefill 287. No 1, 4 or 8 thread cell
did. The sweep ran as a background job while the Claude Code session sat
idle redrawing its terminal UI on Akuma's framebuffer console, and that
process had used about 20 CPU minutes in the first 30 minutes of uptime. A
foreground session used about 8% of a core. Twelve workers on twelve CPUs
stall at every barrier when one core is busy, and fewer workers do not, so
it most likely took a core. The collapse did not reproduce in the
foreground in the same process order (1, 4, 8, 12 threads), after
prefill, alone, or with poll 0. The idle-session cause is inferred, not
measured: no per-process CPU was sampled during the sweep. Run
all-cores benchmarks in the foreground, or check for competing load first.
Raw rows are in [evidence](../evidence/akuma/) as llama-bench-*.jsonl
(the contaminated 12-thread cells stay in llama-bench-<config>-p1/p2), and
every invocation has a note in [runs](runs/) under its label.


## Inference optimizations, 2026-12-24

Kernel 8bdce2d6, zen4 plugin, the model above, all runs in the foreground.

**One prompt pass for routing.** The experiment used to run a prefill-only
routing pass per task, then prefill the same prompt again in each arm.
Every arm captures the same unsteered l_out-12 row on a fresh context, so
routing now happens inside each arm's own pass: a route callback in
src/probe.c sees the row before any delta and returns the delta (none,
the global mean, or the gated mix). The captured row stays unsteered
(the steered copy goes to a scratch buffer). Each arm recomputes the
routing and the run fails unless all three agree bit for bit.
routing_seconds is now the callback's own time, so summary.jq's gated
mean stays comparable. Plain condition, 4/4 threads, same binary inputs:

| Binary | Stock ms | Always ms | Gated ms | Run wall s | Rows that differ |
|---|---:|---:|---:|---:|---:|
| before (10945211) | 573 | 550 | 730 | 36.9 | |
| single pass | 549 | 523 | 550 | 31.7 | 0 of 48 |
| single pass, 8 decode / 12 prompt threads | 504 | 466 | 505 | | 0 of 48 |

Commands, token counts, domains, scores and gates are identical in all
three runs, so neither the change nor these thread counts moved a greedy
decision on this machine. GYM_THREADS (default 4) and GYM_BATCH_THREADS
(default GYM_THREADS) now set decode and prompt threads for experiment
and retry; rows record both. gym speed takes an optional prompt thread
count: `gym speed MODEL THREADS [PROMPT_THREADS]`. Requests here are short,
so thread counts matter less than the llama-bench sweep suggests.

**Fabric clock.** Decode is memory bound under Akuma's powersaved, whose
fabric ladder tops out at fclk_max=1200 (it reads about 29 GB/s of DRAM
traffic during 8-thread decode). With powersaved stopped and the ceiling
written by hand, stock llama-bench at 8 threads, pp512/tg128, three
repetitions, interleaved:

| fclk_max | Pass | pp512 tokens/s | tg128 tokens/s |
|---:|---:|---:|---:|
| 1200 | 1 | 536.4 | 44.4 |
| 2000 | 1 | 524.9 | 64.8 |
| 1200 | 2 | 522.7 | 45.1 |
| 2000 | 2 | 531.5 | 64.5 |

Decode gains 45% and prefill does not move. The display underflow flag
stayed 0. powersaved was restarted afterwards and restored its own ceiling.
The fabric samples taken during these runs are not valid: the firmware
metrics feed is enabled by powersaved, so with it stopped they read a
stale 1000. Akuma's power experiment measured about 11 W socket power at
the 1000 MHz level against 19 to 21 W with the ceiling open, so this is a
power trade, and the ladder lives in Akuma's powersaved, not here. Record
fclk_max with every decode measurement. A first sampling run at the
powersaved default (tg256, 8 threads, 47.0 tokens/s, fabric 1200 under
load) and the earlier 4-thread smoke run (pp128 178.8, tg32 44.3, BLAS
loaded) were run directly without record.sh.

**Core clock.** experiments/clock.c times a dependent add chain, about one
add per cycle, as an OS-independent clock estimate. Akuma, single runs:
1 thread 3.41 then 4.23 GHz; 6 threads 3.02 mean (1.36 to 4.50); 12
threads 2.63 mean (2.46 to 2.94). The 1.36 GHz thread is half the all-core
rate, as if two threads shared one CPU while others idled. Unconfirmed.
Compare on Linux before reading anything into it.

During this work a bare `herd` (which runs a second supervisor, not usage)
briefly started duplicate services. They were killed before these
measurements; three stayed as unreaped zombies with parent 0.

[Pop!_OS comparison plan](pop-comparison.md).
