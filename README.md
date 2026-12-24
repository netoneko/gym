# Gym for Akuma

Start with stock [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B),
[Unsloth Q4_K_M](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF), short commands
and selectively included box docs. One local server, one shell tool, no GPU.
The server handles JSON constraints. The Python host handles execution.

## Yoga quick start

On a connected Linux machine run `sh fetch.sh` (533 MB, pinned revision and
SHA256). Copy q.gguf and this checkout into a disposable Alpine edge amd64
Akuma box with community enabled. From a parent with box available you can
start with `box run --rm -i alpine:edge sh`. Stage files inside before testing.
Run from the checkout throughout.

```sh
apk add llama-server python3
sh yoga.sh
sh serve.sh
```

yoga.sh moves all CPU plugins except Haswell to a disabled subdirectory
in the box. Undo with `mv /usr/lib/llama.cpp/disabled/*.so /usr/lib/llama.cpp/`.
Use only in a fresh throwaway installation. See Akuma
docs/archive/LLAMA_CPP_PORT_REMOVAL.md for the Yoga invalid opcode with
AVX-512 advertised and missing XCR0 state. Check server logs for Haswell.
On normal Linux skip yoga.sh and use llama-server on PATH (tested b13368).
If package flags differ check llama-server --help. No vision projector needed.

In a second shell in the same environment run

```sh
python3 check.py
mkdir -p runs
for mode in plain docs route; do
    python3 bench.py stock dev "$mode" > "runs/$mode.jsonl"
done
python3 replay.py
python3 bench.py stock test route > runs/test.jsonl
python3 agent.py 'Print the current directory.'
python3 agent.py 'Print target.txt using cat.' 'Use cat to print the file named by the previous output.'
```

Only agent.py executes commands, after individual confirmation. Keep the
box disposable with no secrets or sensitive mounts. Commands have all the
caller's privileges. A timeout on the shell cannot guarantee descendant cleanup.
A plain Alpine image lacks Akuma's box binary. For real box management run
the client in an environment with box and nesting support, or on the parent
with access to the same loopback server. Verify `box ps` manually first.
No automatic host bridge. A successful model stop provides no proof of success.

For embedded RustPython call `agent.run(task, shell, post, hints=None)` or
`agent.sequence(list_of_steps, shell, post)`. Supply synchronous host functions
post(dict) returning the decoded chat completion and shell(command) returning
(exit_code, combined_output). Bundle both txt files in the working directory.
This avoids importing subprocess and urllib in the embedded path. The wire
format is a single JSON command compatible with a bash(command) adapter.
One prompt allows five turns. Multiple arguments give one call per step,
passing output only when the next request mentions "previous output".
The reference CLI uses CPython. Neither RustPython nor Akuma was run here.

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

Regenerate the small reference with `python3 prepare.py ../akuma`.
Only the committed userspace/box/README.md blob is read, excluding all
submodules, archived instructions and local edits. Snapshot f8de58d420a7123cc42efaf6603e1dccf42a3568.
Review changes before benchmarking. See [research](RESEARCH.md).

See the [Weightsfile draft and edit discovery workflow](WEIGHTSFILE.md) and [example recipe](Weightsfile).
