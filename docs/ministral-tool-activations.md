# Where Ministral 3 3B calls tools

**Measured** means direct observations from local files or inference. **Source** means published material or code. **Proposal** covers hypotheses, estimates and decisions. Labels apply through the paragraph or table. Sections 1–3 document the work before the activation runs.

**Proposal.** Keep the typed writer. Count individual actions and check for progress. Try a reversible intervention only after a causal test. There is no evidence yet for a particular tool layer or head.

## 1. What we can publish

**Source.** Mistral publishes [Base](https://huggingface.co/mistralai/Ministral-3-3B-Base-2512), [Instruct](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512), [Instruct BF16](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512-BF16) and [GGUF](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512-GGUF) under Apache 2.0. Yes, modified weights can be distributed, including commercially. Follow [sections 2–4 and 6](https://www.apache.org/licenses/LICENSE-2.0). Include the license, prominently mark changed files, retain applicable notices and carry forward relevant NOTICE attribution if present. The license gives no general trademark rights. Check rights to any new training material separately.

**Source.** Publisher file metadata below. Count one representation per checkpoint. The first three rows include vision and have 3,849,090,048 parameters. BF16 is the published higher precision option. The standard Instruct file mixes FP8 and BF16.

| Release and file listing | Weight bytes |
|---|---:|
| [Base BF16, two shards](https://huggingface.co/mistralai/Ministral-3-3B-Base-2512/tree/6f9c4b12a95b139af68670a6713616b757923735) | 7,698,286,633 |
| [Instruct, model.safetensors](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512/tree/d07744a1b69c36ce86636d90ac03c7ca710d40d4) | 4,672,099,184 |
| [Instruct BF16, two shards](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512-BF16/tree/ef287ce8b4b5f858eaf679e9d6402265beb8624f) | 7,698,286,633 |
| [Instruct GGUF files](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512-GGUF/tree/eb599d408350ea2bb60452cb86be7c7b2fc28227) | BF16 text 6,866,745,504 · Q4_K_M text 2,147,023,008 · separate BF16 vision projector 841,501,856 |

**Source.** The model release includes Tekken tokenizer data and the [Jinja template](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512/blob/main/chat_template.jinja). Mistral's [mistral-common license](https://github.com/mistralai/mistral-common/blob/main/LICENSE) is Apache 2.0. Its [instruction encoder](https://github.com/mistralai/mistral-common/blob/9db9a26128ca9956cede7d59a5d5d37ae4fea330/src/mistral_common/tokens/tokenizers/instruct.py#L1487-L1541) shows separate name, arguments and result encoding. These are public implementations of the protocol. The releases do not supply the full training corpus, tool traces or the original end-to-end training and grading harness. I found no way to reproduce the training from them.

**Source.** The ggml authors publish [llama.cpp under MIT](https://github.com/ggml-org/llama.cpp/blob/7c3a2127f/LICENSE). All llama.cpp references below use stock commit `7c3a2127f64eb579177cd73ac1a3d83f01a1d545`. Its [Ministral parser, lines 65–145](https://github.com/ggml-org/llama.cpp/blob/7c3a2127f/common/parsers/ministral3.cpp#L65-L145) recognizes this template without a call ID. It can allow prose before a call. Auto mode triggers the name and JSON grammar lazily at the marker. Required mode sets a minimum of one call. Grammar can enforce shape while accepting a semantically wrong string.

**Measured.** [Meow](../experiments/tbench/meow.py) is readable here. I found no Gym root license or Meow file license granting redistribution. The upstream licenses do not establish one for this loop.

### Wire example

**Measured.** Local GGUF SHA256 `9ed150d4367e68df0ac8e1540f6ddc65b42d0ee26378329d1ecbca60f93fc5f8` matches the publisher's Q4_K_M object. I read its template, vocabulary and merge ranks. For an assistant with empty prose and this exact compact JSON string, then a tool returning two letters, the segments are

~~~text
[TOOL_CALLS]bash[ARGS]{"command":"pwd"}</s>
9 48782 32 19227 19145 12592 102443 46005 2

[TOOL_RESULTS]OK[/TOOL_RESULTS]
7 13257 8
~~~

**Measured.** Join segments without a newline. The JSON pieces are `{"`, `command`, `":"`, `pwd`, `"}`. The example uses the template's argument string path. Spaces change IDs. A conversation starts with BOS 1. System delimiters are 17/18, available tools 5/6 and instruction 3/4. Each parallel call repeats marker, name, ARGS and JSON. The assistant ends once with EOS 2. Tool content is raw text between 7 and 8. There is no trailing EOS on the result. Token 33 exists but the template omits it. HTTP tool IDs live outside this sequence.

### Static evidence

**Measured.** [weights.py](../experiments/tool-activations/weights.py) uses read-only mmap. It hashes the file and unpacks selected rows using the ggml authors' [Q6_K layout](https://github.com/ggml-org/llama.cpp/blob/7c3a2127f/ggml/src/ggml-quants.c#L1949-L1985). There are 156 Q4_K, 27 Q6_K and 53 F32 tensors. The 131,072 by 3,072 embedding is Q6_K. There is no separate output matrix. Row 9 has L2 norm 0.3442. Its cosine with ARGS is 0.6168, with opening TOOL_RESULTS 0.6000, with unused CALL_ID 0.6391, with bash 0.1990 and with EOS −0.0228.

**Source.** [mistral3.cpp lines 32–42 and 261–273](https://github.com/ggml-org/llama.cpp/blob/7c3a2127f/src/models/mistral3.cpp) reuse embeddings for output after final normalization. Thus row 9 minus row 2 reads a particular raw logit gap. **Proposal.** Similarity to an unused marker warns against inferring function from cosine. Editing the tied row can change how a previous call is read too.

## What happened in the logs

**Measured.** I used newline-terminated finished records with exit and binary reward in `ts/out/{literal,tasks50}-ministral-{1,2,3}-{bash,bash+write}/rows.jsonl`. I joined task IDs to `system-bg12000-r0-TASK/requests.jsonl`. I used final reward, one vote per attempt. These are repeated tasks. Both corresponding server logs name this Q4_K_M file. The HTTP alias is `lfm3`. A sampled response identifies `b13694-9d50d17f7`. I cannot verify the historical file hash from the alias.

| Measured literal passes | Round 1 | Round 2 | Round 3 | Total |
|---|---:|---:|---:|---:|
| Bash | 6/16 | 5/16 | 6/16 | 17/48 |
| Bash plus write_text | 10/16 | 11/16 | 9/16 | 30/48 |

**Measured.** On all three plus-write `lit-percent` attempts the instruction ends with two backslashes. The first parsed write_text argument ends with one. The transcript reports 22 bytes written. All three failed. The loss was already visible at the API boundary. These logs cannot distinguish raw generation from server parsing. The two arms also change the system prompt and schema.

**Measured.** In tasks50 Bash, 114 of 150 attempts requested exactly one Bash call, 12 requested none and 24 requested several. I counted response tool_calls, including parallel entries. The 12 no-call attempts are separate from actions. For `ic-2` the three rounds show why counting requests can hide a loop.

| Round | Requests | Rows field bash_calls | Requested Bash calls | Wall seconds | Reward |
|---|---:|---:|---:|---:|---:|
| 1 | 2 | 1 | 1 | 2.78 | 0 |
| 2 | 19 | 18 | 117 | 199.69 | 0 |
| 3 | 16 | 15 | 16 | 41.49 | 1 |

**Measured.** All three exited zero. One response in round two contains 54 calls. I cannot substantiate a 60 s cutoff here. All 150 attempts offered only Bash. I found no Goose arm here to verify the claimed webfetch/task rate. **Proposal.** Test positive cases with indispensable local mock tools and matched unnecessary cases before treating non-use as a defect.

## 2. Finding a cause

**Measured.** The [builder](../experiments/tool-activations/build.py) reads real requests. It takes successful HTTP turns from normally exited attempts with auto choice, short logged prompts (at most 480 tokens) and complete stop/tool finishes. It excludes mixed prose plus call starts. [Capture](../experiments/tool-activations/capture.py) takes the earliest eligible round per task. It replays a text-only reconstruction. Tool JSON spacing, key order and special-token handling can differ from the historical server. No historical prompt token dump was available. Never run these arguments.

| Measured split | Last input observed | Positive label | Train positive/total | Held out positive/total |
|---|---|---|---:|---:|
| decision, tasks50 Bash | first result close 8 | next reply calls again | 5/31 | 2/15 |
| name, both suites plus write | call marker 9 | first name write_text versus bash | 10/42 | 5/20 |
| args, literal plus write | ARGS 32 after write_text | decoded text contains a backslash | 5/11 | 2/4 |

**Measured.** Decision measures observed continuation versus ending with text. It supplies no oracle for task completion. Name is confounded by suite. All eligible tasks50 first choices in this arm were Bash. Args measures slash presence. It cannot identify correct escaping. The only double-terminal-slash task lacks a successful paired example.

**Source.** [Gym probe](../src/probe.c) captures the last row. Tool mode sets positions and the final output explicitly, disables flash attention and adds two hooks. [Mistral graph lines 165–256](https://github.com/ggml-org/llama.cpp/blob/7c3a2127f/src/models/mistral3.cpp#L165-L256) and [attention lines 3520–3524 and 3762–3772](https://github.com/ggml-org/llama.cpp/blob/7c3a2127f/src/llama-graph.cpp#L3762-L3772) give the hook order. For each block 0–25 collect the 4,096-wide pre-projection `kqv_out`, the post-attention residual `ffn_inp`, the MLP contribution `ffn_out` and final residual `l_out`. The last three have width 3,072. There are eight KV heads. Use no adapter during capture. The graph also names the residual sum ffn_out before renaming it l_out. Reject duplicate or missing hooks.

**Proposal.** Compare nearest training centroids by balanced accuracy. Prespecify l_out-12 and treat the other sites as exploratory. Fit directions on training tasks only. Choose sites and strengths on separate calibration cases. Freeze those choices before fresh evaluation. Hold out entire templates and related NL2Bash/InterCode families there.

**Proposal.** Build matched pairs with identical schemas. Vary one fact at a time.

1. At [/INST] compare act versus explain. At [/TOOL_RESULTS] compare verified success versus a recoverable error for the same objective. Match result length and status wording. Include genuine multi-step successes, greetings and abstentions. At the end of identical assistant prose compare marker 9 versus EOS 2. At reply start compare 9 against ordinary text as well. An answer can stop after prose.
2. Force the same prefix through token 9. Swap only the required operation. Balance order, aliases and distractors. Score full candidate name log probabilities through ARGS. Check the first divergent token for multi-token names.
3. Fix the name and prefix through 32. Pair one versus two slashes, literal backslash-n versus newline and quote versus plain text. Teacher-force up to the last shared token before the encoded bytes diverge. A tokenizer can merge punctuation. Compare likelihoods of complete candidate continuations through the closing quote. Decode JSON once. Check decoded bytes and sandbox file bytes separately.

**Proposal.** In a fresh context cache the clean row. Replay the corrupted prefix and replace one aligned row or head slice before downstream computation. Reverse the swap. Compare raw pre-grammar log odds against clean, corrupted, self-swap, unrelated donor and equal-norm random changes. Test necessity by mean replacement or subtracting the projection on a fitted unit direction. Test sufficiency by adding both signs at the same position. Recompute downstream tokens after each change. Require a selective, reversible shift on new pairs and improvement under the real grammar and sandbox grader. Check other two decisions for spillover. The signed check below uses Gym's existing l_out-12 callback.

## 3. What to change on Akuma

**Source.** Stock [llama.h lines 733, 771 and 783](https://github.com/ggml-org/llama.cpp/blob/7c3a2127f/include/llama.h#L733-L790) exposes LoRA loading, adapter selection and control vectors. [llama-adapter.cpp lines 24–28 and 65–76](https://github.com/ggml-org/llama.cpp/blob/7c3a2127f/src/llama-adapter.cpp#L24-L76) add a vector and skip layer 0. [llama-graph.cpp lines 1919–1950](https://github.com/ggml-org/llama.cpp/blob/7c3a2127f/src/llama-graph.cpp#L1919-L1950) adds the scaled low-rank product. These references establish stock support. I did not test Akuma HIP.

**Proposal.** Costs below are estimates for shared memory on the 13 GB Radeon 780M system. No throughput or power measurement is implied.

| Option | Cost and scope | Risk and use |
|---|---|---|
| Harness first | Keep Q4. Meow already has [direct Bash and byte writer](../experiments/tbench/meow.py#L607-L726). Validate schema once. Offer a literal input reference or byte-count feedback. Cap parallel calls, count actions and detect repeated identical action/result pairs. | Blind slash doubling corrupts correct data. A hard cutoff can kill a later success. Record budget exhaustion separately. Test one diagnostic retry inside isolation. |
| Steering | Keep Q4. One F32 direction is 12 KiB. All 25 eligible layers take 300 KiB. Stock control acts across positions. A last-row callback can synchronize GPU and host. | Try a gated continuation adjustment only after causal evidence. Global steering can invent actions or suppress needed retries. |
| Baked directional ablation | For a residual writer W and unit d, use W′ = W − d(dᵀW). Apply offline in higher precision, then quantize once. Stream matrices. Runtime shape and matmul cost stay fixed. | This removes one component of a write. The skip path survives. Requantization can obscure small edits. Compare with an identically requantized unedited control. Broad permanent damage is possible. |
| Small LoRA | Keep Q4 and load an adapter. Rank 8 F16 on Q and V for 26 layers uses 2 × 8 × 26 × (3072+4096+3072+1024) bytes, about 4.47 MiB plus metadata and scratch. Extra matmuls per token. Train elsewhere. | Consider supervised done versus continue after gathering reviewed balanced examples. Check premature done, needless calls, argument bytes and unrelated abilities. Merging implies another quantization step. |

**Proposal.** Drop weight work for these failures if matched patches fail to beat shams on fresh tasks, if harness-only matches graded completion at lower cost, or if abstention, exact bytes or legitimate multi-step completion regress. Count passes, false actions, abstentions, requests, elapsed time and energy per completion. A shorter failure is still a failure.

## Reproduction

**Measured.** Gym base `34b15e0257eeb71dd3caa38fda0e86cdccfa94d4` plus this worktree. [Task revisions and IDs](experiment.md#inputs-and-task-contract), [InterCode MIT](../experiments/licenses/InterCode), [NL2Bash MIT](../experiments/licenses/NL2Bash) and [local literal cases](../experiments/tasks-literal.py). The log snapshot carries task IDs but no independent upstream revision proof. Keep raw prompts private.

~~~bash
S=/tmp/claude-1001/s/557341086524/scratchpad
G="$S/wt-gym-lfm3/runs/models/Ministral-3-3B-Instruct-2512-Q4_K_M.gguf"
T=/tmp/claude-1001/s/555866205648/scratchpad/ts/out
# Install NumPy in ignored build space if it is missing.
mkdir -p runs/tmp
TMPDIR="$PWD/runs/tmp" python3 -m pip install --no-cache-dir --target runs/pydeps numpy==2.2.6
export PYTHONPATH="$PWD/runs/pydeps${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s experiments/tool-activations
# Run this only to create a new snapshot. Reuse the original to reproduce the recorded results.
if [[ ! -f runs/ministral-frozen/manifest.json ]]; then
  python3 experiments/tool-activations/freeze.py "$T" runs/ministral-frozen
fi
STOCK_REPO="$S/llama-wt-gfx1153" nice -n 19 bash experiments/tool-activations/run.sh "$G" runs/ministral-frozen decision
export LLAMA_DIR="$PWD/target/llama-7c3a2127f64eb579177cd73ac1a3d83f01a1d545"
export LLAMA_LIB="$LLAMA_DIR/build/bin"
for mode in args name; do
  nice -n 19 bash experiments/tool-activations/run.sh "$G" runs/ministral-frozen "$mode" || break
done
~~~

**Source.** The wrapper records capture output and stderr with [record.sh](../experiments/record.sh). It runs the readout verification before scoring. Scores and checks are under `runs/tool-MODE-*`. The capture waits for 5,120 MiB available before starting each fresh context. The runner uses a CPU-only stock build and disables flash attention in tool mode. It captures one last-row state per hook and records the replay token count, terminal token, raw logits for 9 and 2, and greedy top token. The analysis uses whole hooks, including the entire attention block output. The scan therefore has 104 sites per mode.

## Results

**Measured.** The 12 frozen run directories contain 396 finished attempts. The builder replayed one eligible attempt per task per mode, choosing the earliest eligible round. The snapshot records one SHA256 per input file. Capture used CPU-only llama.cpp, two model threads, nice 19, and a 512-token context and batch. Every capture began with a fresh process and context. The run notes record observed runtime and environment. Historical labels come from the transcripts. Local replay is a second measurement using reconstructed text and an unmasked output head. The original server's exact serialized prompt and decoding decisions are unavailable.

**Measured.** Leave-one-task-out refits the same nearest-centroid classifier for every task and every permutation. Balanced accuracy averages sensitivity and specificity. The site-wise intervals average two 97.5% Wilson intervals for the observed class rates. They describe the realized out-of-fold predictions and do not capture fitting dependence, site selection, or uncertainty on a new population. The permutation tests preserve class counts. They use all distinct labelings for small spaces and 9,999 random draws otherwise. The scan-adjusted p-value compares a site's observed score with the maximum over 104 sites in every shuffled dataset. The planned l_out-12 comparison is reported separately. Additional shuffles preserve counts within a suite for name, within the joint median-split prompt/result length and error cells for decision, and within the literal-backslash and backslash-word cells for args. These coarse controls cannot account for every difference between prompts.

### Capture checks

**Measured.** All 123 task rows had exactly 104 finite hooks at the expected widths. The last tokens matched the intended boundaries (8, 32 and 9 for decision, args and name, respectively). In every row and every layer, `ffn_inp + ffn_out` equaled `l_out` in F32. Three prompts per mode were replayed twice in independent processes. The hooks and next-token statistics matched exactly in all nine pairs. For those nine prompts, an independent RMS normalization and dequantized tied-head readout from `l_out-25` recovered llama.cpp's raw top token. The largest absolute gap discrepancy for tokens 9 and 2 was 0.026 logits. This verifies the captured final row against the local forward pass. The historical server's serialized sequence remains unverified.

**Measured.** See the recorded [decision](runs/20261229T162448Z-ministral-decision-508.md), [args](runs/20261229T163730Z-ministral-args-227.md), [name](runs/20261229T164221Z-ministral-name-2212.md) and [Qwen smoke](runs/20261229T165622Z-ministral-qwen-probe-smoke-9192.md) invocations. The three captures took 654, 283 and 824 recorded wall seconds, respectively, including repeat checks and recorder overhead. Minimum available memory at process launch was 7,664, 8,084 and 8,034 MiB, respectively. The Qwen regression probe returned the expected 72 rows.

### Decision

**Measured.** 7 of 46 tasks called again. The old split contained 5/31 and 2/15 positives in training and test, with zero shared task IDs. All 46 tasks entered the leave-one-task-out analysis. The replay was four tokens shorter than the logged prompt length on every task. The replay's greedy top token was 9 on 6/7 calls and 2/39 historical non-calls. The other 38 prompts had ordinary top tokens. Token 2 was never top, so a raw 9-minus-2 gap does not establish that a call wins over ordinary text.

| Measured decision predictor | Balanced accuracy | Nominal 95% interval | True positives / true negatives |
|---|---:|---:|---:|
| Prompt tokens | 0.885 | [0.588, 0.942] | 7 / 30 |
| Tool-result characters | 0.747 | [0.496, 0.920] | 4 / 36 |
| Word `error` | 0.643 | [0.478, 0.840] | 2 / 39 |
| Planned `l_out-12` | 0.903 | [0.622, 0.983] | 6 / 37 |
| Best scanned `kqv_out-21` | 0.916 | [0.641, 0.988] | 6 / 38 |

**Measured.** The planned site's single-site p-values were 0.0002 under free shuffling and 0.00989 within the confound cells. Its corresponding scan-adjusted p-values were 0.0003 and 0.02845. The best site's scan-adjusted p-values were 0.0002 and 0.00501. Multiplying the planned conditional single-site p and the best conditional scan-adjusted p by three for the three modes gives 0.02967 and 0.01502. The central 95% of the decision maximum null ranged from 0.484 to 0.808 under free shuffling and from 0.670 to 0.903 within the confound cells. Both rows beat the length baseline in balanced accuracy by only 0.018 to 0.031. They gained specificity and lost one positive. The within-cell result leaves room for finer length effects or other prompt differences.

**Measured.** A follow-up sensitivity check used prompt-length quartiles, keeping the tool-result length split and error indicator. Across the 588 distinct labelings, the planned site's conditional single-site p was 0.01020. The best site's conditional scan-adjusted p was 0.00170.

### Args

**Measured.** 7 of 15 tasks returned a parsed write argument containing a backslash. The original split had zero shared task IDs. A literal backslash in the user message was a stronger predictor than any activation. The text word `backslash` alone scored 0.500 [0.307, 0.709]. Conditioning on both indicators left seven possible labelings, including the observed one.

| Measured args predictor | Balanced accuracy | Nominal 95% interval | True positives / true negatives |
|---|---:|---:|---:|
| Literal backslash in user message | 0.938 | [0.531, 0.991] | 7 / 7 |
| Planned `l_out-12` | 0.661 | [0.294, 0.901] | 4 / 6 |
| Best scanned `ffn_inp-0` | 0.804 | [0.402, 0.959] | 6 / 6 |

**Measured.** The planned site's single-site p-values were 0.177 unconditionally and 0.714 after conditioning. The best site's scan-adjusted p-values were 0.218 and 0.857. Args provides no evidence for a distinctive activation signal for slash presence or correct escaping.

### Name

**Measured.** 15 of 62 tasks called `write_text` first. The literal suite contained 15 `write_text` calls and one Bash call. All 46 tasks50 cases chose Bash. The original train and test sets shared zero task IDs.

| Measured name predictor | Balanced accuracy | Nominal 95% interval | True positives / true negatives |
|---|---:|---:|---:|
| Suite alone | 0.989 | [0.809, 0.998] | 15 / 46 |
| Planned `l_out-12` | 0.989 | [0.809, 0.998] | 15 / 46 |
| Best scanned `kqv_out-15` (tied) | 1.000 | [0.826, 1.000] | 15 / 47 |

**Measured.** The planned site's unrestricted single-site p was 0.0001. It rose to 1.0 when the permutations preserved each suite's label counts. The best site's scan-adjusted p rose from 0.0001 to 0.0625, the minimum possible with 16 within-suite labelings. The best sites classified the single exception to the suite rule. This sample gives little leverage to separate name choice from suite.

### Signed decision check

**Source.** [causal.py](../experiments/tool-activations/causal.py) uses the planned `l_out-12` site. It estimates the mean positive minus mean negative residual on the original 31 training tasks and applies one quarter of that vector. Each of the two positive prompts from the original holdout and the negative prompt nearest their mean length get a zero-delta replay, both signs of the fitted direction and both signs of four seeded equal-norm Gaussian directions. Gym resets model memory before each forward pass. The only changed tensor entry is the last prompt row at the selected layer. The endpoint is the raw logit of 9 minus that of 2. The zero-delta gap must be within 0.01 of the original capture before any intervention measurements count. These tasks were held out of the direction fit and were also part of the earlier leave-one-task-out scan.

~~~bash
# With G, LLAMA_DIR, LLAMA_LIB and PYTHONPATH from Reproduction above.
export LD_LIBRARY_PATH="$LLAMA_LIB:${LD_LIBRARY_PATH:-}"
export GYM_BIN="$(command -v python3)" GYM_RUN_MODEL="$G" GYM_CHECK_DECODE=1
export GYM_LLAMA_REV=7c3a2127f64eb579177cd73ac1a3d83f01a1d545
export GYM_RUN_SUMMARY=../ministral-tool-activations.md
cargo build --locked --features probe -j 2
causal_out=$(mktemp -d runs/tool-causal-XXXXXXXX)
decision_capture=runs/tool-decision-HkTD5WHE/capture.jsonl
nice -n 19 bash experiments/record.sh ministral-decision-causal \
  experiments/tool-activations/causal.py target/debug/gym "$G" \
  "$decision_capture" "$causal_out/deltas.f32" > "$causal_out/results.jsonl"
~~~

Replace `decision_capture` with the corresponding `capture.jsonl` when replaying the decision mode into a new output directory. For the finer length check, run `OPENBLAS_NUM_THREADS=1 nice -n 19 python3 experiments/tool-activations/analyze.py "$decision_capture" --decision-prompt-bins 4`.

**Measured.** The signed check completed 33 CPU forwards in 153 recorded wall seconds with four threads. The fitted and random directions all had L2 norm 0.634. Zero-delta gaps matched the originals exactly for all three prompts. The changes below are relative to each zero-delta gap. [Signed check run](runs/20261229T165627Z-ministral-decision-causal-396.md).

| Measured held-out prompt | Transcript called again | Zero-delta gap | Fitted + change | Fitted − change | Range of eight signed random changes |
|---|---|---:|---:|---:|---:|
| `ic-13` | Yes | 18.606 | +0.114 | −0.099 | [−0.224, +0.414] |
| `nl-2307` | Yes | 8.021 | −0.052 | −0.417 | [−0.563, −0.011] |
| `ic-19` | No | 7.237 | +0.229 | −0.225 | [−0.390, +0.048] |

**Measured.** The fitted signs moved the gap in opposite directions on two prompts. Both lowered it on the third. On every prompt, at least one random change was larger in absolute value than either fitted change. The check supplies no consistent directional advantage over the random controls. It tests one dose and three prompts, so it leaves smaller effects and other sites unresolved. No completion, abstention, or tool execution outcome was measured.

**Proposal.** Follow up on decision with fresh matched tasks and identical schemas. Hold prompt and result length fixed while varying verified success versus recoverable failure. Preserve the original tokenized prefixes and measure the call marker against plausible ordinary continuations. The current data do not justify editing weights, and the args and name results give priority to improving the task contrasts.
