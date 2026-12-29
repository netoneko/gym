# Sage v0

Sage is a single-sequence, greedy Rust interface to llama.cpp. The workspace
defaults to Gym, whose standard root build and tests use Rust dependencies.

## Build and link

The pinned MIT llama.cpp revision is `a5c906e234dd896beff7882dd406ca8f42b6b5a9`.
Set `SAGE_LLAMA_DIR` to the clean checkout. Cargo builds out of tree under
`target/`, with the CPU libraries linked statically by default. The
`vulkan` and `hip` features select shared GPU builds. For a finished
shared build set `SAGE_LLAMA_LIB` to its CMake `bin/` directory and put
that directory on `LD_LIBRARY_PATH` at runtime. The build checks the source
revision and local changes, and checks the generated revision header and
linked versions for shared builds. The CPU path and the finished shared
build were verified on Linux x86-64. The Vulkan build loads the model
and generates on a Radeon 780M (2026-12-30); parity on Vulkan and HIP is pending.
The CPU builds use the CMake C/C++ toolchain and the comparison runner uses
Python 3.11 or newer.

```bash
export SAGE_LLAMA_DIR="$(realpath ../llama-sage)"
nice -n 19 cargo test --locked -j 3 -p sage-sys
```

The static CPU link and model-free backend initialization test passed.
The [static CPU smoke run](runs/20261229T224142Z-sage-static-smoke-893.md)
loaded the pinned GGUF, tokenized `List active boxes.` and returned eight
generated IDs on three threads. The [final static smoke](runs/20261229T225356Z-sage-static-final-2766.md)
returned the same IDs with the reusable CPU pool. Both decoder logs passed
the error scan.
All inference runs used Qwen3.5-0.8B-Q4_K_M, SHA256
`bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517`.
Sage reads UTF-8 input with `--text`, flat IDs or explicit batches of IDs
with `--ids`, and emits generated IDs followed by a JSON timing line.

```bash
export SAGE_TEST_MODEL="$(realpath ../models/Qwen3.5-0.8B-Q4_K_M.gguf)"
nice -n 19 cargo build --locked -j 3 -p sage
export GYM_RUN_MODEL="$SAGE_TEST_MODEL"
export GYM_LLAMA_REV=a5c906e234dd896beff7882dd406ca8f42b6b5a9
export GYM_RUN_SUMMARY=../sage-v0.md
printf 'List active boxes.' |
  GYM_BIN=target/debug/sage GYM_CHECK_DECODE=1 nice -n 19 bash experiments/record.sh \
  sage-static-smoke "$SAGE_TEST_MODEL" --text --count 8 --threads 3
```

## Greedy parity

The [CPU parity run](runs/20261229T224230Z-sage-cpu-parity-2.md) matched all
64 generated IDs on each of eight [token fixtures](../evidence/sage-v0/fixtures.json).
There was no first differing token. The unmodified server rendered the first
request at each recorded source path via `/apply-template`. Its `/tokenize`
used `add_special: true` and `parse_special: true`. The resulting 435–457
token prompts cross logical and physical batch boundaries. See the original
task provenance and corpus notices in [the experiment runbook](experiment.md).

Both binaries used the same shared CPU libraries on AMD Ryzen 7 8845HS
(x86-64 Linux), four inference threads, 2,048 context, 256 logical batch,
128 physical batch, and auto flash attention. The server used one slot with
fit, warmup, context shifting, prompt cache, RAM cache and checkpoints
disabled. For exactly 64 decisions both sides ignored EOG. The completion
request applied only the temperature sampler at temperature zero. The
[final build](runs/20261229T225436Z-sage-cpu-parity-final-2.md) also matched
all 512 output IDs under this configuration. The comparison checks inference
equivalence on existing Gym development cases.

```bash
nice -n 19 cmake -S "$SAGE_LLAMA_DIR" -B target/sage-server \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON \
  -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF -DGGML_BACKEND_DL=OFF \
  -DLLAMA_BUILD_COMMON=ON -DLLAMA_BUILD_TOOLS=ON -DLLAMA_BUILD_SERVER=ON \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
  -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_OPENSSL=OFF
nice -n 19 cmake --build target/sage-server --target llama-server --parallel 3
export SAGE_LLAMA_LIB="$PWD/target/sage-server/bin"
export LD_LIBRARY_PATH="$SAGE_LLAMA_LIB"
nice -n 19 cargo build --release --locked -j 3 -p sage
export GYM_RUN_MODEL="$SAGE_TEST_MODEL"
export GYM_LLAMA_REV=a5c906e234dd896beff7882dd406ca8f42b6b5a9
export GYM_RUN_SUMMARY=../sage-v0.md
GYM_BIN=sage/check.py nice -n 19 bash experiments/record.sh sage-cpu-parity \
  parity --model "$SAGE_TEST_MODEL" --server "$SAGE_LLAMA_LIB/llama-server" \
  --sage target/release/sage --raw "runs/sage-parity-$(date -u +%Y%m%dT%H%M%SZ)"
```

## Snapshots

A snapshot contains the pinned library's full context memory, the next
token position and a copy of the final logit row. It is process-local and
can restore into any session borrowing that same model handle with the same
configuration. Restore replaces attention and recurrent state together.
Failed native decode or restore poisons the session. Compatibility and size
checks run before native restore.

The [ignored CPU model tests](runs/20261229T224428Z-sage-cpu-snapshot-2.md)
verified bit-for-bit logit rows and identical IDs during continuation replay,
including after a different continuation, interleaving two snapshots and
restoring into a fresh session. A different configuration, a separate load
of the same model file and a deliberately truncated checkpoint were
rejected. The 10-token snapshot occupied 21,318,506 payload bytes.
That run's save and restore took 12.32 ms and 11.43 ms.
The [final snapshot tests](runs/20261229T225357Z-sage-cpu-snapshot-final-2.md)
passed with reusable pools, at 9.80 ms to save and 2.23 ms to restore the
same payload in that run.

```bash
GYM_BIN="$(command -v cargo)" GYM_CHECK_DECODE=1 nice -n 19 bash experiments/record.sh \
  sage-cpu-snapshot test --release --locked -j 3 -p sage -p sage-sys \
  -- --ignored --nocapture --test-threads=1
```

## Cost

Each comparison used four fresh-process pairs in AB/BA/AB/BA order, with
the server and Sage running serially. Both used the same libraries, four
CPU threads, the 435-token `nl-12333` fixture and 64 generated IDs. The
model hash read before each series warmed the filesystem cache. Startup
includes context creation. The server startup timer runs from launch
through the first successful health poll. Sage times through context setup.
TTFT starts at prefill internally, and server HTTP TTFT additionally
includes local request and streaming overhead. The server's prompt timer
includes scheduling and the first sample. Sage measures prefill through
logit availability and times the first sample separately. Decode throughput
counts the 63 steps after the first sample. Peak memory is Linux process
`VmHWM`. Checkpoints were disabled for the matched ordinary prefill
schedule and warmup was disabled on the server.

The [first cost run](runs/20261229T224529Z-sage-cpu-cost-2.md) produced
median decode speeds of 62.53 and 63.32 tokens/s for Sage and the server.
The [timing breakdown](runs/20261229T224649Z-sage-cpu-cost-breakdown-145.md)
located the difference in forward time. Sage used llama.cpp's disposable
CPU pools, while the server attached a reusable pool. Sage now owns and
attaches reusable pools with the same default settings. The [reusable-pool
run](runs/20261229T225145Z-sage-cpu-cost-threadpool-2.md) recorded 57.80 and
59.21 median tokens/s. The server varied from 54.56 to 63.22 tokens/s
within the series, while Sage ranged from 56.88 to 60.40 tokens/s. The
[affinity-controlled run](runs/20261229T225413Z-sage-cpu-cost-affinity-124.md)
assigned both programs logical CPUs 8, 10, 12 and 14, one thread per
physical core. Medians across the four pairs follow.

| Metric | Sage | llama-server |
| --- | ---: | ---: |
| Startup through readiness, ms | 427.3 | 474.7 |
| Prefill, tokens/s | 368.5 | 354.8 |
| Internal TTFT, ms | 1181.2 | 1234.1 |
| Decode through sampling, tokens/s | 65.47 | 61.35 |
| Forward portion of decode, tokens/s | 65.81 | 64.33 |
| Peak RSS, KiB | 839,932 | 853,576 |

Server HTTP TTFT was 1235.2 ms. Sage's inference path spent a median
5.23 ms sampling the 63 subsequent tokens. The server measured 36.18 ms
in its sampler across all 64 decisions. Sage directly scans the logit row;
the common server path fills the candidate array and applies its sampler
chain. That extra sampling work accounts for most of the affinity-controlled
decode-time gap. Forward rates were close, and the end-to-end ordering
reversed between the unpinned and affinity-controlled series.

```bash
GYM_BIN=sage/check.py nice -n 19 taskset -c 8,10,12,14 \
  bash experiments/record.sh sage-cpu-cost-affinity \
  cost --model "$SAGE_TEST_MODEL" --server "$SAGE_LLAMA_LIB/llama-server" \
  --sage target/release/sage --raw "runs/sage-cost-$(date -u +%Y%m%dT%H%M%SZ)"
```

## Server checkpoint control

With 32 server checkpoints and ordinary Sage prefill, the
[checkpoint control](runs/20261229T224710Z-sage-cpu-parity-checkpoints-2.md)
diverged in six cases. All controls other than checkpoint count matched the
initial CPU run. The server made four prompt decode calls in place of two,
splitting at 132 and four tokens before the end. The controls keep the
64-token assertion. Sage accepts explicit ID batch boundaries for testing
that alternate prefill schedule. The [matched checkpoint run](runs/20261229T225057Z-sage-cpu-parity-matched-split-248.md)
then matched all 64 generated IDs on each of the eight fixtures.

The [raw-logit diagnostic](runs/20261229T225005Z-sage-cpu-logit-difference-104.md)
interposed the existing logit getter on the shared CPU build. It captured
one full pre-sampling row per process at each first divergent token after
an identical generated prefix. All 248,320 floats matched after applying
the same batch boundaries. Changing the prefill boundaries alone accounts
for the observed differences.

| Case | First differing step, zero-based | Ordinary Sage / checkpointed server ID | Max absolute logit distance | RMS logit distance | Matched-batch max distance |
| --- | ---: | ---: | ---: | ---: | ---: |
| nl-993 | 20 | 264 / 279 | 0.725008 | 0.151650 | 0 |
| ic-17 | 51 | 8385 / 958 | 0.737420 | 0.138921 | 0 |
| ic-19 | 26 | 310 / 440 | 0.775126 | 0.166874 | 0 |
| skip-0 | 23 | 4087 / 5707 | 0.966950 | 0.216263 | 0 |
| skip-1 | 14 | 1066 / 3766 | 0.683094 | 0.152195 | 0 |
| skip-2 | 5 | 279 / 1092 | 0.629192 | 0.140361 | 0 |

Use the parity command above with `--checkpoints 32` to reproduce the
differing cases and record their output. Add `--match-checkpoint-split`
for the matched schedule. Each new invocation needs a fresh `--raw`
directory. The diagnostics consume the recorded JSONL from the deliberately
mismatched run.

```bash
nice -n 19 c++ -std=c++17 -shared -fPIC -Wall -Wextra -Werror \
  -I "$SAGE_LLAMA_DIR/include" -I "$SAGE_LLAMA_DIR/ggml/include" \
  sage/trace-logits.cpp -o target/sage-trace-logits.so -ldl
difference_report=runs/20261229T224710Z-sage-cpu-parity-checkpoints-2/data.jsonl
GYM_BIN=sage/check.py nice -n 19 bash experiments/record.sh sage-cpu-logit-difference \
  diagnose --checkpoints 32 --differences "$difference_report" --tracer target/sage-trace-logits.so \
  --model "$SAGE_TEST_MODEL" --server "$SAGE_LLAMA_LIB/llama-server" \
  --sage target/release/sage --raw "runs/sage-diagnose-$(date -u +%Y%m%dT%H%M%SZ)"
```

## Workspace checks

`cargo build --locked`, `cargo fmt --all --check`, `cargo test --locked`
and `cargo clippy --locked --all-targets -- -D warnings` passed from the Gym
root. Sage's model-free tests and Clippy passed for both Sage packages
using the static CPU build. Compile-fail doctests verify session lifetime
and thread confinement. The real-model tests are ignored by default and
read the model path from `SAGE_TEST_MODEL`.

## Review

Built by Sol (gpt-6.2-sol) from a brief, reviewed and rerun by Claude on 2026-12-30: all model-free and model tests pass again.
Known limits: a failed assertion inside ggml calls `abort()` and ends the process, which no wrapper can catch; a session poisoned by a failed decode
cannot be revived with a snapshot and must be made anew; snapshots live in memory only.
The speed comparison was made while kernel builds ran on the same machine, so read it as "no slower", not as a gain.
The prefill split matters for whoever compares later: other batch boundaries, same tokens, and the greedy text may differ.

GLM reviewed the boundary on 2026-12-30 and passed it. From her list: a failure inside the bridge now has its own error (`Error::Bridge`), and a failed backend start is
documented as final. Open, in this order: the 9B's snapshot bit for bit on the GPU, and a run on Akuma, the real target, whose C++ runtime differs from the one tested here.
