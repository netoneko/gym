# Training-free experiments

## What can transfer

[Weight-space programming](https://arxiv.org/abs/2612.01168) includes synthesizing
small networks for structured problems. That result gives little reason to
expect hand-written weight changes to encode an OS command API in a pretrained
hybrid transformer. Separate syntax, command knowledge, planning and speed.
JSON schema addresses syntax. A few hundred tokens of committed reference
provide updateable knowledge. Neither solved sequencing here.

[ROME](https://arxiv.org/abs/2202.05262) localizes factual associations before
a rank-one update. A shell task depends on flags, argument order and state.
Editing one association such as container → box risks breaking unrelated
queries. Test locality on ordinary shell and coding controls. Qwen's
[architecture](https://huggingface.co/Qwen/Qwen3.5-0.8B) mixes recurrent
and full attention blocks, so layer choices from GPT experiments need validation.

### Direct edit tested

With Python 3.11+ and gguf==0.19.0 installed in a local venv, stop the
server and run

```sh
python3 edit.py q.gguf gain97.gguf 0.97
MODEL=gain97.gguf sh serve.sh
# second shell
python3 bench.py gain97 dev route
```

The script scales 4 F32 post-attention normalization gain tensors in
blocks 20–23 on a fresh copy. This perturbs late feed-forward inputs,
including nonlinear gates. It tests sensitivity without requantizing or
touching packed weights. The choice of layers and gain was exploratory.
No exact-score benefit. Keep stock. Restart without MODEL to roll back.

### Activation experiment, optional and unverified

[Contrastive activation addition](https://arxiv.org/abs/2312.06681) averages
activation differences across paired prompts and adds a scaled direction
during inference. Try this for verbosity or command style. The six seed
pairs in vector.sh contrast instructions, so topic and token alignment
can confound them. They are a smoke test. Expand with paired successes
and explanations on disjoint tasks before drawing conclusions.

Use the [llama.cpp generator](https://github.com/ggml-org/llama.cpp/tree/b13368/tools/cvector-generator)
from a matching source build (the downloaded server bundle omitted it).

```sh
cmake -S ../llama.cpp -B ../llama.cpp/build -DLLAMA_BUILD_TOOLS=ON
cmake --build ../llama.cpp/build --target llama-cvector-generator -j 4
PATH="../llama.cpp/build/bin:$PATH" sh vector.sh
sh serve.sh --control-vector-scaled shell.gguf 0.25 --control-vector-layer-range 12 22
```

Compare dev and replay after each restart at zero, +0.25 and -0.25.
Check generator logs for captured layers and compare raw outputs against
zero. Hybrid graph support needs verification. A loaded file alone proves
little. Reject regressions in command accuracy, stopping or latency.

### Task vectors and GLM

[Task arithmetic](https://arxiv.org/abs/2212.04089) uses a fine-tuned
checkpoint minus its parent. We lack an Akuma-tuned sibling. Subtracting
GLM and Qwen is undefined across incompatible parameters. A base-to-chat
delta mixes many unrelated changes. If aligned adapters become available,
sweep one scale first. [TIES](https://arxiv.org/abs/2306.01708) addresses
conflicting signs when combining several deltas. Merge in float then
quantize once and remeasure. No RL dependency.

For a teacher comparison supply a GLM post adapter to agent.step with
the same task and schema. Keep teacher requests opt-in. No data was sent
to GLM. Collect only verified short action sequences from separate tasks,
strip secrets and use retrieved examples before spending compute on SFT.
Freeze fresh tests after tuning. Count invalid commands, premature stops,
wall time and actual state changes.

### Runtime priorities

Repeat warm and cold trials with THREADS=2, 4, 6, 8 and record backend,
kernel revision, memory and prompt/decode timings separately. Compare
identical GGUF and prompts under Linux and Akuma. Inspect
Akuma scripts/benchmarks/bench_llama.py and docs/archive/LLAMA_CPP_AKUMA_VS_ALPINE_PERFORMANCE_GAP.md.
If prompt time dominates, shorten the reference or improve prefix reuse.
If decode stalls, compare thread scaling and scheduler overhead before
forking. For startup faults compare --no-mmap with RSS and load time.
Keep the model resident. If sequence reliability dominates, compare a
larger sibling under the same latency budget before kernel work.
