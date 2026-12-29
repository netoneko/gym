# From shell requests to a scored steering experiment

For historical reproduction set `export GYM_LEGACY_SH=1` before running. New runs default to Bash. The Linux Bash backend also needs ldd and /bin/bash.

The pilot asks whether changing one intermediate activation improves the
first command a small local Qwen produces. It also tests whether the model
can refrain from acting. [Results](results.md) include failures. This is a
one-command study. The agent never sees a shell result during generation.

## Inputs and task contract

The 12 action prompts are a hand-selected development sample. IDs after
`nl-` are one-based lines of [NL2Bash all.nl](https://github.com/TellinaTool/nl2bash/tree/d6b9f5bdff45621d190134e31ab63b7bf7002190/data/bash).
IDs after `ic-` are zero-based entries in [InterCode test_queries.json](https://github.com/princeton-nlp/intercode/blob/c3e46d827cfc9d4c704ec078f7abf9f41e3191d8/data/nl2bash/test_queries.json).
InterCode uses NL2Bash material. Keep these related sources separate in
reports. Only the instructions are imported. Gym supplies synthetic files,
reference commands and checks. The data notices are in experiments/licenses.
Four local skip prompts test false invocations. The importer pins upstream
revisions and SHA256, and never executes downloaded code. Checked-in
instructions suffice offline. To refresh from those revisions run
`sh experiments/import.sh` and review the diff.

experiments/tasks-more holds 34 more prompts from the same two sources, chosen as import.sh says and scored apart
from these. experiments/tasks-third holds 63 more: 34 NL2Bash prompts further along the same shuffle, 21 InterCode prompts from its
/testbed set (`fs1-`) and 8 from its set without files (`fs4-`), whose IDs are zero-based entries of nl2bash_fs_1.json and nl2bash_fs_4.json.
experiments/tasks-literal.py writes 16 of our own that ask for a file with an exact text, to test quoting. experiments/tasks-slow holds three of our own whose commands take seconds.

Run `bash experiments/fixtures.sh` to materialize the [Harbor layout](https://docs.harborframework.com/tasks/overview)
in experiments/tasks. Edit the generator, since generated files are ignored.
Each folder has instruction.md, task.toml, environment/Dockerfile and setup.sh,
solution/solve.sh and tests/test.sh. The verifier writes a binary reward
to /logs/verifier/reward.txt. This local profile additionally supplies
/logs/agent/stdout. A Harbor adapter must capture that file for output tasks.
The local backend uses setup.sh directly, ignores Docker and TOML settings
and enforces its own limits. Arbitrary Harbor environments, upstream benchmark
scores and full Harbor CLI interoperability are outside this pilot.

## Rebuild on Linux

The host needs Rust, CMake, a C/C++ toolchain, Bash, jq, standard GNU
utilities, prlimit, bubblewrap with usable user namespaces, and a **static**
/usr/bin/busybox. Check with `file /usr/bin/busybox`. Use stock llama.cpp
7c3a2127f64eb579177cd73ac1a3d83f01a1d545 at ../llama.cpp. Use a separate
checkout if the sibling has moved. From the gym root run

```sh
sh fetch.sh
cmake -S ../llama.cpp -B ../llama.cpp/build -DCMAKE_BUILD_TYPE=Release \
  -DGGML_NATIVE=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
cmake --build ../llama.cpp/build --target llama -j 4
export LLAMA_LIB="$(realpath ../llama.cpp/build/bin)"
export LD_LIBRARY_PATH="$LLAMA_LIB:${LD_LIBRARY_PATH:-}"
cargo build --locked --release --features probe
cargo test --locked --features probe
gym="${CARGO_TARGET_DIR:-target}/release/gym"
model=q.gguf
run=$(mktemp -d)
echo "$run"
"$gym" probe "$model" 'List active boxes.' > "$run/probe.jsonl"
test "$(wc -l < "$run/probe.jsonl")" -eq 72
bash experiments/fixtures.sh
"$gym" experiment "$model" experiments/tasks > "$run/plain.jsonl" 2> "$run/plain.log"
"$gym" experiment "$model" experiments/tasks examples > "$run/examples.jsonl" 2> "$run/examples.log"
```

Check both exit statuses and inspect stderr. Each output must contain 48
rows. Inspect commands with `jq -r '[.task,.arm,.command]|@tsv' "$run/plain.jsonl"`.
Run reviewed predictions through the Linux backend. To regrade archived
runs without inference, substitute evidence/pilot/predictions.jsonl and
evidence/pilot/examples.jsonl as inputs.

```sh
for variant in plain examples; do
  bash experiments/grade.sh "$run/$variant.jsonl" > "$run/$variant-scores.jsonl" || exit 1
  jq -scf experiments/summary.jq "$run/$variant-scores.jsonl"
done
```

## What the intervention does

[Activation Steering Adapter](https://arxiv.org/abs/2602.04935) motivates the
mid-layer, domain-conditioned, signed intervention. This is a small
adaptation. It replaces learned routing and standardized probes with raw
Euclidean centroids. It changes the task, prompts, model and evaluation.
The paper's MTU-Bench F1 cannot be compared to our pass counts.

1. For each of two domains (text processing and filesystem operations),
   experiments/calibration.txt contains eight prompts. Pair each with the
   same request preceded by a no-execution instruction. The first four
   pairs estimate a mean positive minus negative direction. The last four
   fit separate positive and negative centroids. The synthetic negatives
   share a prefix, so the detector may learn wording.
2. Capture the 1,024 F32 values at l_out-12 for the last prompt token.
   Use a fresh context state for each input. The prompt is rendered in
   src/experiment.rs with a closed, empty thinking block. The examples
   condition repeats calibration with the same four demonstrations used
   at test time.
3. Route to the nearest domain midpoint. Compute the difference between
   squared distances to the negative and positive centroids, divided by
   squared centroid separation. Scores with magnitude below 0.2 give zero,
   otherwise use the sign. These are uncalibrated scores.
4. Stock leaves the row untouched. Always adds the mean of both directions.
   Gated adds the signed sum of 75% routed direction and 25% global mean.
   The C callback changes the row once before later layers run. No weights
   change. Each arm routes from its own unsteered row in the same prompt pass
   and rotates arm order. Until 2026-12-24 a separate routing pass came first,
   with identical outputs (akuma.md, Inference optimizations).
5. Greedy decode stops on newline, end token or 64 tokens. Reject capped
   action commands. Set token positions explicitly on every batch. An early
   debug run without advancing positions failed and was discarded.
6. Each action runs in a fresh bubblewrap namespace with a disposable
   /testbed, a small BusyBox command set, no host network and no model or
   verifier mounts. Limit wall time to 4 seconds, CPU to 2 seconds, address
   space to 128 MiB and individual file size to 64 KiB. These limits do
   not bound total disk or guarantee security against hostile workloads.
   Use a disposable VM for unreviewed corpora. The grader runs separately
   with read-only task state. Reference solutions must pass and untouched
   fixtures must fail before results count. Require exit zero, reward one
   and matching file names and contents against the oracle. diff does not
   check all metadata. SKIP controls are text-only and never execute.
   Status 125 denotes a rejected action. A score row's exit field on a
   control is a placeholder.

## Moving to Akuma later

Start by transporting the frozen predictions and generated task directories.
Replace only the Linux sandbox adapter with fresh Akuma boxes. Verify
the BusyBox applets and fixture paths, stage setup, capture stdout, then
grade outside the agent with a read-only view. Check oracle and untouched
controls on both systems before comparing rewards. Never give model commands
a parent shell. Next compare identical model and prompt runs with matched
thread counts. The existing static CLI can run ordinary agent and bench
commands. The experiment needs the probe feature and matching target
libllama libraries. No Akuma or Docker run is claimed here.
