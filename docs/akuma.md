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
prepares local library links and explicitly loads only libggml-cpu-haswell.so
to avoid the historical AVX-512 state issue. It does not change system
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
The current gating implementation runs prompt processing twice.
