# Gym for Akuma

See [native Akuma deployment and measurements](docs/akuma.md) for Bash boxes, model throughput and run logging.

See [what we tried and let go](docs/discarded.md) before trying an idea again.

See [tool combinations](docs/tool-combinations.md) for bash, Python and a file writer on four models, and for Ternary-Bonsai.

See [Bonsai tool activations](docs/bonsai-tool-activations.md) for what the model knows before it calls a tool again, and [the same on Ministral](docs/ministral-tool-activations.md).

See [one-retry experiment](docs/recovery.md) for the feedback comparison and reproduction steps.

See the [local shell experiment](docs/experiment.md) and [results](docs/results.md) for the ASA-inspired comparison and Harbor task profile.

Rust CLI for local Qwen3.5-0.8B shell experiments. The default binary uses
the loopback llama-server API and edits GGUF directly. It runs without Python
or linked llama libraries. agent.py remains the reference implementation.
The optional probe links stock libllama through a small C ABI shim.

## Yoga / Akuma amd64

Build on Linux with the musl target installed, or use cargo build --release
inside a Rust-equipped Alpine devbox. Run from this checkout.

```sh
cargo test --locked
cargo build --locked --release --target x86_64-unknown-linux-musl
cp target/x86_64-unknown-linux-musl/release/gym ./gym
sh fetch.sh
./gym inspect q.gguf | sed -n '1,5p'
./gym plan -f Weightsfile
./gym build -f Weightsfile -o gain97.gguf
```

The last build is optional. Ship gym, examples.txt, hints.txt, serve.sh,
yoga.sh and the original q.gguf to a disposable Alpine edge Akuma box with
community enabled. Include Weightsfile to repeat edits there. The example
gain change tied stock. Keep stock for inference.

```sh
apk add llama-server bash
sh yoga.sh
sh serve.sh
```

yoga.sh moves CPU plugins other than Haswell into a disabled subdirectory.
Use only in a fresh box. Restore with
`mv /usr/lib/llama.cpp/disabled/*.so /usr/lib/llama.cpp/`.
See Akuma docs/archive/LLAMA_CPP_PORT_REMOVAL.md for the Yoga AVX-512
invalid opcode issue. Akuma d9733f62 and later enable AVX-512 state, so
yoga.sh is only needed on older kernels (docs/akuma.md). Check the backend in server logs. Skip yoga.sh on
ordinary Linux. In a second shell with the same loopback interface run

```sh
mkdir -p runs
for mode in plain docs route; do
    ./gym bench stock dev "$mode" > "runs/$mode.jsonl"
done
./gym replay
./gym bench stock test route > runs/test.jsonl
./gym agent 'Print the current directory.'
./gym agent 'Print target.txt using cat.' 'Use cat to print the file named by the previous output.'
```

Only agent executes predictions. Each requires a typed y and runs via
timeout 20 /bin/bash -c with the caller's privileges. A timeout cannot guarantee
descendant cleanup. Use a disposable box without secrets or sensitive mounts.
The CLI buffers output, concatenates stdout then stderr and sends back the
last 800 characters. A single task gets up to five turns. Multiple arguments
give one command each, passing the last 500 characters only for tasks mentioning
"previous output". A plain Alpine image lacks the box utility. Verify box ps
and nesting support before attempting container administration.

The static x86_64 musl binary was tested on Linux. Akuma execution is pending.
On the development host, regenerate the references with
`./gym prepare ../akuma`. Only the committed userspace/box/README.md blob
is read. No submodule traversal. The snapshot at f8de58d4 regenerated
identically at d054c8e3. Benchmark prompts and replay fixtures live in tasks.json.

## Activation probe

Tested against stock ggml-org/llama.cpp 7c3a2127f. Use matching headers and
shared libraries. Build separately from the portable musl binary.

```sh
cmake -S ../llama.cpp -B ../llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=OFF
cmake --build ../llama.cpp/build --target llama -j 4
export LLAMA_LIB="$(realpath ../llama.cpp/build/bin)"
export LD_LIBRARY_PATH="$LLAMA_LIB:${LD_LIBRARY_PATH:-}"
cargo build --locked --release --features probe
target/release/gym probe q.gguf 'List active boxes.' > trace.jsonl
```

Set LLAMA_DIR to override the sibling checkout. Pass a raw prompt up to 512
tokens, including any desired chat template. Each JSON line contains name,
L2 norm and final-token F32 values. On the pinned Qwen model this captured
attn_residual, ffn_out and l_out across all 24 layers. Compare matched
prompts with identical endings. Capture alone cannot establish causality.
The server is unnecessary for probe, inspect, plan and build.

See [Weightsfile](WEIGHTSFILE.md) for editing and [research](RESEARCH.md)
for the experiment design. Inspect, plan and build currently read the entire
model into memory. Budget at least one model-sized allocation plus overhead.
Build stages a full output copy and verifies the hash before publication.
## Measurements

Linux Ryzen 7 8845HS, b13368, CPU 4 threads, greedy decoding, 4096 context,
128 generation cap. Raw records in evidence/ include elapsed time and server
timings. Single pass, warm server, variable prefix cache.

| Variant | Dev exact /8 | Separate exact /8 |
|---|---:|---:|
| Plain | 1 | 1 |
| Always include examples | 3 | unmeasured |
| Short prompt + routed docs | 5 | 8 |
| Same + 0.97 weight gain | 5 | unmeasured |

Routed dev median 287 ms per request and 65 generated tokens/s. No Yoga
speed claim. Routing changes prompt and doc selection together. Test cases
were written before the routing change and cover commands in the reference.
These are tiny lookup and syntax probes. Exact scoring penalizes harmless
variants like grep -n and extra -i. One dev reply hit the token cap.
The plain model proposed an unrelated kill command. Keep confirmation enabled.

Replay requires exact ordered actions against canned output and a stop for
free-form runs. Free-form passed 0/3. Explicit steps passed 1/3 on the
file lookup. The box command included -i and the script writer dropped
the echo inside the script. No generated command ran in these measurements.
Before autonomous use, test real postconditions in disposable boxes, including
container cleanup, expected stdout and running generated code with fresh inputs.

## License

BSD 2-Clause (see `LICENSE`). The task prompts taken from InterCode and NL2Bash
stay under the MIT license; their notices are in `experiments/licenses/`.
Forks and models used by the experiments, and patches to other projects, keep
those projects' licenses.
