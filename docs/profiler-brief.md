# Sage: neural profiler, path replay, and the first Specter intent

**Implementation handoff for Opus — 30 December 2026**  
Target: Gym / Sage on Ryzen, stock Ternary-Bonsai-2-9B Q2_0.  
Reference revision: Gym main `5ed3e3b85bad845e47ca7abcf565aae5d3c8afe7`. Read current main and existing code before editing. This is a new experiment, not a request to rebuild Sage or change the compaction study.

## 1. Objective

Build sufficient instrumentation and a controlled microbenchmark to justify implementing Specter's first neural intent, provisionally `TASK_NEW` (task creation). Identify operation-specific activation signatures, replay particular neural execution paths in an offline simulator, and establish whether a guarded intervention can improve actual task management.

Think HotSpot, not another generic agent orchestrator. User traffic is not deterministic either; that has never prevented profile-guided pipeline optimization. What matters is learning useful distributions, measuring the costs of fast paths, establishing guards, validating results, and retaining ordinary execution as fallback. Neural execution is probabilistic; semantic equivalence cannot be assumed as it can for conventional bytecode.

The eventual abstraction is a Specter *intent* compiled or configured as one or more internal runtime **passes**. Passes may be invisible to the API client, but must be observable in our traces. The client sees the committed, valid protocol response and authorized effects, never a discarded speculative branch. No external side effect may be hidden, speculatively executed, or silently replayed.

The immediate research track is independent of generational compaction, evidence graphs, distributed execution, and future LISP-like intermediate representations. Do not implement those here.

## 2. What the data already says

Read [activation paths](https://github.com/netoneko/gym/blob/5ed3e3b85bad845e47ca7abcf565aae5d3c8afe7/docs/activation-paths.md), [neuron map](https://github.com/netoneko/gym/blob/5ed3e3b85bad845e47ca7abcf565aae5d3c8afe7/docs/neuron-map.md), [task atlas](https://github.com/netoneko/gym/blob/5ed3e3b85bad845e47ca7abcf565aae5d3c8afe7/docs/task-atlas.md), and [Specter](https://github.com/netoneko/gym/blob/5ed3e3b85bad845e47ca7abcf565aae5d3c8afe7/docs/sage-jit.md).

- The atlas primarily exercised file work and Bash. In the paired comparison, typed tasks were used to plan only 4/27 multipart cases; List and Typed both achieved 27/36 composite success. Validity of invoked task calls is not the same as propensity to invoke them.
- The neuron search examined 98,304 FFN activations across eight sampled blocks. Twenty selected stop-associated coordinates generalized to unseen jobs: template/class aggregate ranking rounded to 1.00, with a development-calibrated threshold catching 92% of stops at 16% false alarms. This is **intention to stop**, not correct completion. Twenty judgement candidates are unconfirmed, and the list class was too sparse to rank. No causal interventions have been shown.
- The whole-layer remaining-work signal is confounded by execution stage; its shuffled control remains high. A new benchmark must decouple operation, position, and actual task state.
- New live Specter run: 20 new jobs, three rounds (60 episodes), 38/60 correct before review and 38/60 after. Eight wrong stops held, zero saved; 37 right stops held, zero spoiled. Of 3,601 seconds, 632 were spent from held turns onward (not necessarily all incremental overhead). No review changed a file. Fifteen reached the turn cap without an answer.
- Two other checks on 54 known episodes, from the same stop/environment: ordinary command-based review saved 1/16 wrong stops and spoiled 0/38 correct; request plus changed-file facts saved the same 1/16 and spoiled 1/38. These are development observations, not independent confirmation. The checked cases are no longer unseen.

**Implication:** bounded rewind machinery works; generic textual reconsideration is not a demonstrated optimizer. Keep ReviewStops off by default and use text guidance as a baseline. Target the absent task-management operation directly; do not assume suppressing stop is enough or that an activation readout is a correctness oracle.

## 3. Instrumentation

Inspect `sage/sage-sys/src/shim.cpp`, `sage/sage/src/{lib,main,stats}.rs`, `experiments/atlas/replay.py`, existing Prism capture and Specter interfaces. Reuse the existing replay format, Rust wrappers, and output parity tests.

Current hook stores at most eight selected tensors; it reads the last token of each contiguous FP32 tensor and selects either block output (`l_out-*`) or gated FFN (`ffn_swiglu-*`). Do not assume every architecture/backend exposes all tensor types identically.

### Required capture capabilities

- All model layers, dynamically discovered sizes; no fixed eight-block ceiling.
- Simultaneous block input/output, residual and FFN post-gate capture. Where available, expose FFN gate/intermediate/projected outputs, individual attention-head outputs, recurrent layer state/output, and logits. Discover actual tensor names/shapes and record semantics, layouts and dtype. Report unsupported hooks explicitly; do not label a combined head tensor as an individual head or a residual as a neuron.
- Dense capture across generation tokens; configurable prefill token positions and batches. Correct alignment of token position, input/output boundary and sampled next token. Tool-marker checkpoints must be distinguished from genuinely early ones.
- Modes: sparse checkpoints, dense selected path, mapped-coordinate watchpoints. Record a profiling-off baseline and validate identical token IDs / equivalent logits and outputs when capture is enabled; quantify tolerances, throughput, RSS/VRAM, copy overhead and trace size. Check across existing Sage/Prism path where practical.
- No full GPU-host copy merely to evaluate a finished watchpoint if a cheaper supported extraction exists. First make it correct; optimize capture later.

FP32 full FFN (12,288 per block) plus residual (4,096 per block), across 32 blocks, is about 2 MiB per token before extra tensors. At 24 tok/s about 48 MiB/s. Use chunked binary data, checked offsets, optional lossless compression and a bounded capture budget. Do not capture every tensor for every prefill position across all runs by default. Store raw local evidence outside Git (Ryzen scratchpad); commit manifests, checksums, summaries, code and small reproducible examples. Avoid private host details in published logs.

### Trace schema

Version the format. Include model hash, quantization, model/backend/build versions, tokenizer/template identity, device/config, seed/sampler settings, case and split IDs, conversation and token IDs, logical checkpoint, layer/tensor/head coordinate, shape/dtype, offset, elapsed time, observed next action, task state before/after, expected operation (offline grading only), receipt IDs and outcome. Include exact input and output IDs needed for teacher-forced replay. Record checkpoint state/provenance or enough information to reconstruct it; checkpoint snapshots may be expensive. Log missing or truncated records.

## 4. Controlled instruction microbenchmark

**No Bash. No filesystem. No network. No compaction.** Use a small deterministic in-memory task store and a write buffer.

Expose the existing typed task operations, adapting their names/signatures only if required for the test:

| Symbolic label | Tool or event |
|---|---|
| TASK_NEW | task.add |
| TASK_UPDATE | task.update |
| TASK_DONE | task.complete (or existing status update) |
| TASK_LIST | task.list |
| WRITE | write(text), stores text in memory and returns receipt |
| RETURN | ordinary final text response, not a tool |

Stable task IDs, typed schemas, deterministic receipts, explicit invalid-ID/duplicate/blocked handling. Keep descriptions and argument schemas comparable where practical; match literal argument contents when testing creation against writing. Preserve actual semantic differences (e.g. an update needs an ID). Do not manufacture a task call for a request that merely asks to write the words.

Cases include empty and prepopulated state; creation of one/multiple tasks; update specific IDs; completion of one/all; query remaining work; correction; blocked or invalid transition; already completed; direct response; write-only request; mixed write/task request. Include near-identical counterfactual pairs with distinct expected transitions, and matched operation positions, including first turn and subsequent turns. Vary phrasing and tool aliases/order in a controlled subset to distinguish semantic intent from names and syntax.

Grade from actual state transition, IDs/content and receipts plus response correctness. Completion here means the requested task-store operation, not proof that external work happened. Keep gold labels outside model-visible input except for explicit teacher-forced and prompt-control arms.

### Sampling and splits

Freeze templates, graders, seed list, allocation, primary metrics, and holdout before results. Start with balanced independent templates for all six labels (suggest 12 development and 8 held-out templates per label, two seeds where feasible; audit cost and adjust before freeze). Group by whole template and paraphrase family, not turns, seeds or token rows. Add separately authored unseen aliases/operation combinations. If natural calls are too rare, expand development cases without inspecting the held-out outcomes; report lack of power if held-out positives are sparse. Do not select held-out cases because the model fails or succeeds.

Run natural generation first. Then exact teacher-forced execution for expected operations and matched controls, plus replay of natural successes and missed invocations. Forced trajectories are useful for mapping and causal experiments but are never counted as spontaneous invocation accuracy. Include deliberately invalid and wrong-ID examples for evaluation, not as accepted actions.

## 5. Differential profiling and the intent atlas

Base comparisons: text/lexical features, generic tool-call indicators, position/counts/history, logits/margins, random matched coordinates or directions, shuffled labels with position and template structure preserved. Correct for exploratory layer/checkpoint/coordinate searches. Report uncertainty grouped by independent job families; no claims from one or two positive jobs.

Compare correct creation with WRITE (same text), other task calls, non-tool answers, missed creation, and incorrect creation. Compare before generation, during thinking, before the first distinguishing tool token, during syntax and argument generation, and after receipts. Prefer signals present **before the operation becomes visible**; later signals can explain what happened but are not early predictors.

Export JSON/CSV and readable docs listing candidate coordinate/layer/tensor, sign, normalization/calibration, temporal window, grouped scores, confusion matrix, lead tokens and measured timing, controls, and source trace IDs. Consider sparse and distributed directions, not just individual FFN coordinates; a neuron may be correlated, not causal. Distinguish operation identity from argument/ID extraction and correctness. Test whether renamed tools carry the semantic signature or only the spelling.

Produce differential heatmaps and per-path timeline views. Do not claim a literal neural ISA or assign semantic labels to every neuron. The six labels are an experimental instruction vocabulary.

## 6. Replay-driven simulator: essential deliverable

Build on `sage-machine`, not a second ad hoc policy engine. The simulator accepts a specific recorded path or an indexed group of paths, with an explicit start checkpoint and stop condition. It must support both:
- **Deterministic trace replay:** replay exact stored token IDs, captured readout/activation events, recorded tool receipt and reference task-state transitions. Run decoder and state machine offline without inference. Compare emitted intents and resulting transitions with actual and expected actions. Exact token replay cannot reveal how the model would respond to an intervention.
- **Branch replay:** restore or reconstruct a particular model checkpoint, change a guard/policy/intervention, and run a fresh suffix with controlled sampler state. Validate restoration and compare with a stock branch. Counterfactual receipts for pure in-memory fixtures must be derived from their branch-local task state, not silently copied from a divergent trajectory.

Provide CLI selectors for trace ID, checkpoint, operation, pass configuration and seed. Save branch parent, model/config hash, input/receipt hashes, expected versus observed transitions, triggered passes, reason for rejection, rollback, and cost. Repeat the same path to test simulator determinism; simulate bad predictions, missing data, invalid IDs, duplicate receipts, timeouts, and exhausted budgets. Verify zero unauthorized or duplicate mutation. A recorded path is an observational fixture, not a universal response cache.

Report detection-to-action latency, per-op confusion, state reconstruction errors, guard hits/misses, spurious transitions, validation/commit/deopt counts, and divergence from stock state. Run fault-injection and fuzz tests; then shadow mode on fresh natural jobs. No simulator-only performance claim.

## 7. First Specter intent and internal passes

Proposed intent `specter::task_new`: operation readout without a causal result is a candidate detector only. The intended execution flow is:

1. Detect candidate task creation at a calibrated early watchpoint.
2. Guard on declared tool capability, current task state, request scope, budget, and model/profile compatibility. No task invention or duplicate creation.
3. Save model checkpoint as needed; run one bounded specialization pass, possibly with a causal activation intervention.
4. Decode and validate actual tool name, full arguments and intended state transition; retain only admissible output.
5. Commit exactly once; otherwise rewind and resume stock generation.

Design a small composable pass interface now, without prematurely generalizing it into a compiler. Each pass records entry/exit checkpoint, version, inputs, intent score/coordinates, guard result, intervention and strength, outputs, validation, timing, commit/deopt reason. Diagnostic tracing goes to Sage/Specter logs; normal client responses stay protocol-compatible. Existing Specter exposes an extra field and inserts visible review thought; add a truly internal trace option. Do not hide committed external actions or user-relevant effects; internal passes may rearrange inference work, not bypass tool protocol or permissions. Debug mode should make every speculative attempt inspectable to the operator.

Fallback must not convert an invalid effect into a valid one by exhausting a retry budget. Reverting to stock model output is acceptable only through ordinary validation; report blockers honestly. Without evidence of task appropriateness, no forced task creation.

### Causality and evaluation (after mapping review)

Implement hooks for zero/no-op, bounded signed activation scaling/addition/ablation and, if practical, patching. Separate directions and intervention positions; signs from probes are not automatically causal directions. Freeze tested strengths and selection using development only. Start from matched checkpoints; compare stock, textual guidance, random layer/norm-matched intervention, positive and negative mapped intervention, and guarded mapped intervention. Include already-finished, write-only and no-tool controls.

Key metrics: correct creation, all requested items with correct contents/IDs, false creation, duplicate or incorrect updates, other operation accuracy, state correctness, text quality, wasted tokens, latency, deopt and overhead. Measure paired confidence intervals by whole case. Bidirectional change in operation propensity supports causality; **only an improvement in verified task management at acceptable collateral cost supports the intent**. If no causal signal, retain the detector or report failure; do not force a success. Net benefit includes capture, guard, checkpoint and rewind costs; do not call a predictor a speedup.

## 8. Order of work and handoff

1. Inspect current implementation, document gaps/available hooks and test capture-off parity.
2. Implement multipoint dense profiler, trace manifest, replay alignment, capture benchmark.
3. Freeze no-Bash typed-task-plus-write suite and run on Ryzen, preserving Bonsai and context configuration.
4. Build differential profiler/atlas, report controls and uncertainties.
5. Build path-indexed simulator, exact replay and branch-replay interface; run invariants and shadow tests.
6. Send Kirill the atlas, trace examples, replay metrics and proposed first pass, with recommended causal test protocol. Pause for approval before live interventions/automatic intents. If the evidence does not warrant TASK_NEW, explain why rather than quietly substituting another target.
7. After approval test causal interventions on fresh cases; only then enable a bounded experimental Specter intent. Keep stock behavior the default.

Commit reproducible code, fixture manifest, tests, short actual-results docs, JSON/CSV neuron atlas and replay examples. Record run failures and locked-file checks. No private model server address, no large raw dumps in Git. Do not edit historical experiment conditions or silently combine the profiler with compaction work.

Naming/aesthetics: old HotSpot flags and diagnostic logs encouraged (e.g. `-XX:+PrintIntentCompilation`, `-XX:+TraceIntentPasses`), use actual existing flag conventions. Proposed names are not implemented APIs. No need to invent a LISP compiler yet.

**Success:** A profiler that tells us when a task-management intent emerges; replay lets us inspect the exact paths and simulate runtime policy; causal tests tell us whether a guarded pass can improve Bonsai. That is the justification for the first Specter intent, not an attractive activation heatmap.
