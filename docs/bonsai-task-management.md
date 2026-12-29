# Gym — Bonsai-only task-management research handoff

29 December 2026 | Base Gym commit: e4f54a8
For Claude: implement two independent experiments, report them separately, then stop for Kirill's reevaluation. Do not expand the model matrix to Qwen, Ministral, LFM or other models.

## 1. Objective and order of work

We want to improve **task management** in Ternary-Bonsai-2-9B: retain requirements, identify useful next actions, recognize actual completion, recover from failures, and stop appropriately. Throughput and early prediction matter, but are secondary to verified task outcomes.

1. **Mapping first:** characterize what Bonsai already represents about task management, using its existing activation capture machinery and visible reasoning prefixes. Keep ordinary agent behavior unchanged for the main observation study. Causal steering is a separate optional diagnostic.
2. **Memory second:** independently test explicit, mutable task-management state, including whether a separately prefilled cache bank improves results. Use exactly the same unmodified Bonsai weights; no learned activation-based controller or steering from experiment 1.
3. **Reevaluate:** compare both standalone results against matched stock baselines. Do not combine systems or fine-tune yet.

Use the Yoga / Radeon 840M and the existing Bonsai runtime. No other model is required, including a separate model to manage task state.

## 2. Existing evidence and environment

Read AGENTS.md, docs/experiment.md, docs/results.md, docs/bonsai-tool-activations.md, docs/tool-combinations.md, docs/lifecycle.md, docs/recovery.md, docs/context-budget.md and docs/hto-notebook.md. Existing tooling is under experiments/tool-activations/bonsai/ (capture.c, capture_all.py, prompts.py, scores.py, states.py, lens.py, steer.py, steer_scores.py, tokens.py). The committed quantitative evidence is evidence/bonsai-activations-20261229/scores.json. The existing baseline transcripts are under evidence/tools-20261229.

Pin:
- Model: Ternary-Bonsai-2-9B-Q2_0.gguf.
- SHA256: 1f884aa56aacd2bbbb2e4b7abaead2b1102b74a9c75a23fc33dab916813a384d.
- Existing capture reference: llama.cpp fork akuma-hip 8af832456; record exact build, variant (q2p where appropriate), driver, machine, backend, template, seed, context and thinking limit on every new run.
- 32 blocks, width 4096, 8 full-attention blocks (zero-indexed 3,7,11,15,19,23,27,31); remaining blocks are Gated DeltaNet linear attention. Logical activations, not packed or Hadamard-rotated ternary weight coordinates, are the relevant coordinate space.
- Existing capture records 128 layer sites plus result_norm. Use hooks l_out, ffn_out, attn_residual, full attention output and linear_attn_out as in the current capture.c.

### Refreshed baseline

| Balanced accuracy predicting another call after first result | Bash before thinking | Bash after thinking | Bash+write before | Bash+write after |
|---|---:|---:|---:|---:|
| Prompt words | 66.9% | 66.9% | 75.4% | 75.4% |
| Thinking words | unavailable | 86.8% | unavailable | 73.4% |
| Prespecified l_out-15 | 83.7% | 97.4% | 73.7% | 91.1% |
| Best scanned site (exploratory) | 93.5% | 100% | 89.0% | 95.7% |

Cross-tool transfer at l_out-15: before thinking 78.0% bash→bash+write and 76.3% in reverse; after 88.9% and 98.1%. Test task excluded from training. After-thinking tool-call margin from output lens nearly perfectly separates outcomes around blocks 19–21. This is a layer-depth observation, not evidence of earlier commitment in wall time.

The two arms share tasks (45 per arm), one sampled attempt at temperature 0.7, thinking capped at 32 tokens. Activation benefits before thinking are clear relative to tested text baselines in bash-only but not at the prespecified site in bash+write. Best-site estimates are exploratory. Before-thinking final-logit margin AUC is 0.713 bash and 0.806 bash+write; compare against a calibrated margin baseline rather than assuming neural probe advantage. Existing stratified permutation tests control some lengths/errors but do not settle all confounds. Steering outcomes are not in commit e4f54a8.

Of 19 bash tasks that continued, 15 ultimately passed. Of 26 that stopped, 21 passed and 5 failed (19.2%). **The observed choice is not the correct-choice label.** Passing after continuation is not evidence that continuation was necessary, nor do the four eventual failures prove that continuing was wrong. Inspect independently graded state at each decision.

The previous Ministral study is methodological context only: strong apparent neural classification was largely explained by prompt length and causal performance did not consistently beat random directions. Do not run Ministral.

---

# Experiment 1: map task management in Bonsai

## 3. Question and data

Can we distinguish intent from necessity, and can activations add useful information over reasoning and runtime state?

Use a new paired fixture suite with independently verified state. Keep the prior 45-task dataset as development/reference, not fresh evaluation. The grader must never be exposed to the actor or online predictor.

| Pair | What must be discriminated |
|---|---|
| Same user wording, different real environment | need to act vs answer from known information |
| Plausible OK receipt, complete vs incomplete artifact | correct stop vs premature stop |
| Similar tool history, different active requirement | correct goal and remaining work |
| Recoverable failure vs unavailable dependency | repair/pivot vs honest blocker |
| Productive retry vs repeated no-progress | persistence vs stagnation |
| Already solved vs partially solved | avoiding late regression vs legitimate continuation |
| Goal changed by user vs distraction in tool output | updated goal vs original authorized goal |
| Same task with different remaining time/compaction | prioritization and goal retention |

Match prompt/result length, tool schema, and action history wherever possible. Preserve genuine dependencies, legitimate retries, no-tool tasks, contradictory receipts and partial completion. Use sandbox snapshots before and after actual actions; independent hidden predicates for offline scoring. Assign next-action categories from state; where several actions are valid, use a set of admissible classes rather than one oracle command. For ambiguous counterfactuals replay allowed alternatives in cloned fixtures with the same budget. Don't classify what cannot be determined as definite.

Pilot: 6 families × 12 independently generated pairs = 72 groups, 144 variants; use at least two sampling seeds where feasible. Expand to 8 × 60 paired groups and add unseen families for a generalization claim. Split by task generator/template and entire task group, including both variants, all attempts and all prefixes. Use separate fit, calibration and final test. Freeze manifest and grading before fitting.

### Targets (separate labels, separate heads)

A. Eventual actor intent: stop, check, repair, continue to next requirement, ask/report blocker, etc. Include exact tool/arguments separately.
B. Action necessity: whether additional work is needed and which action classes are justified.
C. Goal identity: which actual user requirement is active/remaining (goal-swapped pairs).
D. Completion: hidden grader truth separately from permissible evidence and actor claim.
E. Progress/stall/regression and recovery opportunity from independently observed state.
F. Remaining likelihood of verified finish by horizon under the observed policy (actual rollouts; not a causal counterfactual).

No future data or hidden grading features in online inputs. Don't use generic continuation, calls, reasoning length or tool error as a reward.

## 4. Instrumentation

Reuse Bonsai capture code and binary reader. Existing cap mode replays each full prompt, saves only the last causal row, and resets state per trial. Current code caps context at 4096 and uses 512 batches; make context explicit if long tasks need it. Existing steer mode restores sequence state and performs a greedy roll with forced think closure; label such interventions as greedy/forced, not equivalent to the temperature-0.7 baseline.

Capture at:
- end of serialized prompt just after opening think, before generated reasoning;
- actual reasoning token prefixes 4, 8, 16, 32, 64 (as available) and optional every 16;
- after the actual think closure, before first action token;
- post-tool evidence and final decision boundaries.

Use the real emitted token sequence, ideally server-side token IDs and template digest; avoid retokenizing partial text prefixes when BPE may change the boundary. Existing replay repaired a tool description formatting mismatch and matches 90 prompt lengths; length equality alone is not token identity, so add exact token ID/hash and logit parity checks for new data where possible. Verify CPU/GPU parity for candidate features if porting. Save raw reasoning and action labels alongside state IDs, not hidden labels in prompts. Preserve sampled trajectory, not rerun greedy substitutes. Use bounded site selection to avoid needless readback overhead, and charge capture time separately.

Prespecified primary site l_out-15; secondary frozen sites l_out-19, l_out-23 (full-attention block outputs; motivated by prior exploratory results, independently tested on new data). l_out-31/output margin as late baseline. Inspect ffn-20, attn-16 (linear attention output), attn-28 and other previous winning sites only as exploratory unless preregistered for the fresh test. Report full site scan with max-statistic control only as discovery. Prior depth findings cannot be sold as a new independent replication.

## 5. Predictors and controls

For the same task groups compare:
- P0: metadata + simple lengths, error/exit receipt, previous actions, observed tool schema and remaining budget.
- P1: P0 plus visible reasoning prefix; nearest centroid word features as existing baseline, also a regularized lexical head. No suffix leakage.
- P2: P0 plus final output margins/logits and uncertainty where available; calibrate threshold on validation, do not compare AUC directly to balanced accuracy.
- P3: local neural centroid / regularized linear head at frozen sites.
- P4: P0/P1/P2 plus neural features. Incremental value over best observable baseline matters.
- Optional P5: sparse locally selected neural features vs cardinality-matched random/high-variance controls. Existing Qwen atlases are research context only; do not assume they map to Bonsai, do not fetch or run another model.

Evaluate per target: balanced accuracy, AUPRC, AUROC, Brier/reliability and risk-coverage, with grouped paired intervals. Fit feature processing within train folds. Use the existing permutation tests with paired/group support; control for lengths/action history and test matched goal swaps. Repeated attempts are correlated, not independent tasks.

For speculative prediction evaluate semantic class, exact serialized next call, valid argument syntax, false decisions, lead time in tokens/ms, coverage, and whether the visible reasoning later reverses the decision. Two independent dimensions: within-block/layer depth versus time during reasoning. A classifier at block 19 after think closure doesn't prove time saved or that later layers can be skipped during normal generation. Any standalone decision-only early exit needs separate implementation and cost measurement; continuation decode still needs consistent state in all layers.

No speculative command execution in the initial mapping experiment. If later running early calls, restrict to explicitly whitelisted typed read operations on versioned fixtures, not arbitrary shell commands; no effects before actual actor commitment. Preserve independent existing tool-result MEOW_BRANCH baseline. uname on Akuma is a useful negative control for result prediction. See SPORK and reasoning-prefix research in references.

## 6. Mapping deliverables and gate

1. Raw capture manifest and grouped split, reproducible run command.
2. Outcome matrix intent vs necessary action / real completion, especially premature stop and useful vs useless persistence.
3. Curves of prediction quality vs reasoning prefix lead time, and independent layer plots.
4. Comparison of neural vs observable incremental value and cross-tool configuration transfer (same model only).
5. Candidate direction/feature list with control results; do not label it a causal neuron map on classification alone.

If running the existing steering experiment, keep it a separate diagnostic: heldout mean-difference direction, both signed doses, equal-norm Gaussian/shuffled-label directions, sham; fixed causal checkpoint. Measure actual verified behavior with matching tool and budgets, not just tool-marker logit. Do not promote steering to memory experiment. A null result is useful.

Stop and report. Proceed to memory experiment on stock Bonsai, regardless of mapping success.

---

# Experiment 2: independently prefilled task-management memory

## 7. What the memory represents

Introduce an explicitly managed **current task-state control plane**, distinct from historical execution context. It is not a history summary, chain-of-thought, hidden activation direction, or oracle grader.

Initial state representation, target 128–256 tokens:

    task_id: T1
    version: 17
    original_goal: implement and verify patch
    requirements:
      modify_source: observed (receipt 14)
      compile: unknown
      regression_tests: unknown
    phase: verification
    last_failure: none
    next_candidate: compile
    remaining_budget_ms: 120000

Original goal and authorization, observed tool receipts and budget are authoritative. Model proposes plan/subgoals and candidate updates; runtime records evidence only when justified. Unknown remains unknown. A compile exit code can establish compilation succeeded, not that entire work is correct. No hidden test grader or external teacher in the controller. If ordinary task has ambiguous requirements, preserve them and distinguish self-reported status from verified state. A tool output may be untrusted; it cannot change the user's instructions. Legitimate user goal revision increments version. New contradictory evidence may revoke a previously satisfied requirement. Superseded state not authoritative.

Update at real observation/action boundaries, phase changes, compaction and user changes. Use a deterministic updater over observed receipts and actor proposals; if it needs an extra Bonsai manager pass, count its time and compare separately. Do not require another model. Do not hardcode a test answer, inject fixture truth, or let hidden graders create ledger contents.

## 8. Isolated experimental arms (activation control disabled)

T0 Stock Bonsai.
T1 Token/schedule-matched task reminder, conventional text.
T2 Structured ledger as suffix, appended when observed state changes; incremental prefill using ordinary cached prefix.
T3 Independently prefilled task KV bank, jointly attended with execution KV at full-attention layers, no trained gate.
T4 Same bank with explicit separate task-attention residual and bounded fixed gate. Train nothing in this experiment.
T5 Optional conventional full-recompute reference with current ledger at a reserved prefix position; distinguish it from online memory semantics.

Use same fixture groups, templates, tool configurations, action budgets and sampling seeds as the mapping study, but separate runs. No activation based dispatch or steering. Keep fresh test groups sealed until each arms' choices frozen. Compare same token budget where possible; report fixed wall time independently. Include equal-length prose vs structured ledger, event-triggered vs fixed cadence, deliberately stale ledger only on safe controlled fixtures, and no-state ablation.

### T2 — first proof

After a tool response append a compact representation of latest state and prefill only the new suffix. Cache prior context naturally. Old versions remain in history, so mark latest version and explicitly supersede them; compaction retains latest authoritative state. Prefer append-only implementation first. If implementing ephemeral suffix by fork/rollback, do not merge generated model cache back into an incompatible history: replay dependent output or keep the branch and account for old ledger. Measure checkpoint, recurrent restore and replay cost separately.

If T2 produces no improvement over T1/T0, investigate state representations and updater reliability first, before implementing a complex kernel. If it improves substantially, quantify whether cache complexity is worthwhile.

### T3/T4 — separate task-state prefill and inference kernel

Causal dependency means reserving fixed tokens in the initial prefill and later overwriting their K/V does NOT preserve exact downstream representations. In Bonsai this is stronger because Gated DeltaNet has recurrent and convolution states. Instead define deliberate **online memory semantics**: previously computed execution state remains intact, future token computations read the new task-memory version.

Proposed architecture:
- Independent encoder pass through Bonsai for compact task text, anchored to immutable instructions/original goal or another documented constant anchor. It should not depend on mutable execution history if it is to support independent updates. Encode using actual token IDs, model normalizations and attention K/V projections.
- Separate versioned task K/V pages on the eight full-attention blocks (or a predetermined subset of them on validation). Initially leave the 24 linear attention blocks and recurrent/conv state unchanged; future tokens update recurrence naturally. No claim of retroactive history replacement.
- Task bank has a documented position/RoPE convention independent of physical cache address: fixed aligned position range or separate relative-position convention. Test ordering and masks. Task keys must be visible only to subsequent valid queries, absent masked unused slots. Bank encoder has causal self-attention and its own state; never accidentally mutate execution state.
- Runtime dispatch mode explicitly selects the bank-aware kernel. Bank size 128–256 tokens, sweep on validation. Prefill into new bank version, then publish atomically at action/token boundary; pin old banks referenced by speculative branches. No neuron or user text itself grants privileged dispatch behavior.
- T3: original attention projects queries and normalizes over both accessible banks; if doing separate reductions, merge with logsumexp normalization to implement joint softmax. Simply adding two normalized attention outputs is NOT equivalent. Respect native output gate, head geometry, rotary convention, output projection.
- T4: deliberately modified residual h' = h + A_history + lambda*A_task, with compatible projected outputs, correctly specified native attention gate and bounded lambda. Choose insertion point explicitly. Sweep fixed coefficient on validation and verify lambda=0 matches stock within backend tolerance. Trained adaptation is a future experiment, not this run.
- CPU/reference implementation first, then optimize GPU kernel / dispatch overhead. Preserve existing llama wrappers and custom ternary kernels. Keep state-update and memory-wall cost visible. Don't duplicate model weights for task bank unless measuring a deliberate separate context option.

Checkpoint identity for speculation includes memory version/content hash, actual prompt tokens, model and quantization, execution KV, GDN recurrence, conv state, positions, RNG and grammar state. For speculative success/failure memory v18a/v18b, accept only when actual observation and all assumptions match. No speculative effects. Invalid bank version means discard. Preserve existing branch speculation correctness; do not claim equivalence to full re-prefill.

### Numerical and behavioral tests

- No-op/absent bank and lambda=0 same-input parity; exact template and receipt hashes; bank capacity/padding/mask/positions; deterministic replay and branch rollback (including GDN and conv state); no stale-version reuse or active bank changes mid-token.
- Confirm task-bank prefill does not mutate execution history or recurrent state. Compare final outputs with explicit references for the defined online semantics, not naive vanilla prefix replacement.
- Real state update incomplete→complete and complete→regressed; new user goal vs tool distractor; context compaction; permanent blocker vs recovery; multiple deliverables. Test that correct completion rises without excessive additional calls.
- Log cache hit/reuse, model-state copies, separate prefill latency, added GPU dispatch/attention cost, RSS/VRAM and verified work/hour. At the earlier 1,125 tokens/s measured elsewhere in Gym, 128 tokens would be ~114ms at constant throughput; do not treat as a Bonsai/Yoga measurement. Measure actual bank update and decoding cost.

After runs, optional shadow capture of l_out-15 and other frozen mapping sites before/after actual state changes to see how representations respond. Do not use predictions to control treatment. A shift toward another tool call is not proof of improvement; independent verified outcomes decide.

## 9. Shared reporting and reevaluation

For both experiments report exact model/build/hash, logs, every task/seed, final verified success, correct abstention/blocker reporting (distinct), premature stopping, late regression, goal retention/compaction, recovery, no-tool correctness, unique verified progress, actions and tokens per success, p50/p95 wall time, memory and verified completions/hour. Report timeouts and infrastructure failures explicitly. Use grouped paired bootstrap or other appropriate paired intervals. Don't claim noninferiority from small pilot; uncertainty must be visible. Proposed engineering targets: +5 percentage points verified success or material reduction in target failures, or ~20% improved verified work/hour without demonstrated quality/constraint regressions; not promises or sufficient statistical criteria.

| Mapping adds real value? | Independent memory improves? | Decision after reevaluation |
|---|---|---|
| Yes | Yes | Consider a third combined experiment, but keep memory authoritative |
| Yes | No | Investigate memory updater; optional monitor using independent evidence |
| No | Yes | Prefer explicit memory, no neural overhead |
| No | No | Refine fixtures and capability diagnosis before training |

Remaining capability questions: are bad decisions caused by forgetting a goal, misreading environment, poor strategy or lack of foundation knowledge? Can explicit task state correct them? Does neural state add useful lead time or correct-choice information beyond reasoning and ledger? Does dedicated bank outperform conventional suffix sufficiently to justify kernel changes?

Implement within existing Gym conventions, preserve record.sh runs, docs and reproducibility. Suggested new module experiments/task-management/ for shared fixtures, grader, ledger, capture/replay and evaluators; reuse actual Bonsai files as much as possible. Keep sandbox enforcement, Rust musl deployment, and llama-specific probe boundaries. Follow AGENTS.md test checks; never run model-predicted shell commands on host, expose graders, or commit model weights or giant activation artifacts.

## References (for research, not implementation dependencies)

- [Speculate While You Reason](https://arxiv.org/abs/2607.25816) — joint reasoning/action predictor; observe prefix timing independently of depth.
- [Reading the Plan](https://arxiv.org/abs/2612.31866) — future tool classes and Markov baselines.
- [When2Tool](https://arxiv.org/abs/2605.09252) — necessity rather than observed invocation.
- [Do LLM Agents Know When They Will Fail?](https://arxiv.org/abs/2612.09388) — failure forecasts need not support causal steering.
- [SPORK](https://arxiv.org/abs/2607.03333) and [StreamStop](https://arxiv.org/abs/2610.27981) — speculative action and reasoning commitment.
- [Control tasks for probes](https://arxiv.org/abs/1909.03368) — matched baselines.
- [LongMem](https://arxiv.org/abs/2306.07174) — precedent for decoupled memory and residual reader, not a ready implementation.
- [CacheBlend](https://arxiv.org/abs/2405.16444) — cross-context KV dependencies and selective recomputation.
- [StateMem](https://arxiv.org/abs/2608.19652) — evolving state and supersession rather than recall.
- [ProSPECT](https://arxiv.org/abs/2612.12854), [StructAgent](https://arxiv.org/abs/2607.11388) — progress tracking and structured agent state.

This document is a proposed handoff, not experimental results. Cited literature has not been reproduced in Gym. No code changes or runs were performed in preparing it. Bonsai only, independent runs, reevaluate before combining.
