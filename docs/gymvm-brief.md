# GymVM: speculative neural execution and tiered specialization
**Research brief — 30 December 2026**  
Status: proposed design and staged experiments; not a request to start an implementation or benchmark run automatically.

## 1. Objective

Make small local models more capable at autonomous, long-running work without requiring a larger context window or improvements to their base weights. Treat inference as an execution substrate that can be profiled, debugged, scheduled and optimized, rather than treating an agent as a succession of opaque text completions.

The primary regression target is the original Gym NetBSD benchmark: ultimately **beat the original result under comparable conditions**. Recover and pin the original benchmark definition, grading, environment, model, context budget, sampling settings, and baseline measurements before making performance claims. This brief does not establish its exact score or protocol. The longer-term aspirational demonstration is a local Bonsai-class model with effectively 12K context independently creating a working Clojure blog for Quentin.

Neither goal is a claim about present capability. No need to build the whole VM before the basic experiments succeed.

## 2. Evidence we already have

The merged Gym profiler reports that Bonsai can execute task-management tools reliably when asked, but rarely initiates task planning in long jobs (4/27 in the earlier task atlas). The newer matched-family microbenchmark uses ADD, UPDATE, DONE, LIST, WRITE and plain REPLY; it excludes Bash, networking and filesystem manipulation as confounders.

- 432 natural runs; 12 development families and 8 sealed test families, with additional mixed cases and tool-name controls.
- A ridge reader fitted to layer 14 residual activations distinguishes six requested operations at the prompt boundary: 94% on the sealed families, versus 75% for a bag-of-words baseline and 17% uniform guessing.
- 92% under alternate tool names, including meaningless names. This is evidence of generalization within this benchmark, not proof of a general semantic mechanism.
- Random subsets of 256 out of 4,096 residual coordinates achieve 97% on development data. Information is distributed; no specific ADD neuron was isolated.
- 229 selected operation/place/neuron associations replicated their sign on test, 208 with absolute t above 3. These are associations, not necessarily distinct neurons or causal control points.
- In four of five missed ADD runs the reader still predicted ADD, but those four runs came from only two distinct requests. An interesting post-hoc lead, not a demonstrated rescue mechanism.
- Socrates can patch live GPU graph tensors, branch from replay points, compare against an unchanged branch, and replay its own journals. It currently stops at the first tool call or final answer; the full recurrent memory state is not accessible through its debugger.
- Earlier long-task compaction experiments did not establish that summaries retain the required meaning, and generic textual stop-review interventions were not reliably beneficial. Do not extrapolate these results to a proven optimization.

Crucial distinction: the current reader decodes **what a user requested**. It has not yet demonstrated that it can identify spontaneously formed plans, the model's commitment to a tool call, or an abandoned internal intention. Establish these separately.

## 3. Components and responsibilities

| Component | Responsibility |
| --- | --- |
| Gym | Frozen task fixtures, traces, benchmarks, profiler, causal and performance evidence |
| Sage | Inference runtime, task state, scheduling, snapshots, tool dispatch and commit |
| Socrates | Interactive neural debugger, breakpoints, replay, interventions, branch exploration |
| Diogenes | Falsification, counterexamples, ablations, negative results and independent validation |
| Specter | Profile-guided speculative execution and guarded specialized passes |
| Shriek | Possible later Lisp dialect for a restricted assembler IR; explicitly deferred |

Keep interfaces usable by both humans and local automated researchers (e.g. GLM Flash). The production runtime must not require a remote model or an expensive research model. Automated search is bounded and uses development data; final grading and sealed evaluation remain independent. Keep current assembly readable; no Lisp compiler in this milestone.

## 4. Neural intent tracking and execution boundaries

Track candidate intents across decoding, rather than treating a one-shot classifier decision as a committed operation.

Proposed lifecycle:

- OBSERVED: probe reports a candidate representation.
- PENDING: evidence supports tracking it over a relevant decision window.
- ISSUED: a matching tool call is emitted.
- COMMITTED: its actual effect is verified.
- ABANDONED: tracking evidence falls away without corresponding execution.
- EXPIRED: the relevant decision window closes without execution.

An abandoned or expired candidate is a debugging event, not proof of a failure. The intent may have been superseded, forbidden, redundant, ambiguous, or merely a representation of the user's words. Record those cases separately. Use an explicit abstention/OOD mechanism: the six-class reader otherwise has to choose a known class even on arbitrary unrelated reasoning.

At the autonomous-agent boundary a turn typically emits a tool call or terminates; the runtime must also account for malformed output, timeout, cancellation and incomplete generation. Treat tool calls as syscall-like boundaries. Validate relevance, arguments, permissions, prerequisites and expected progress against Sage's state. A direct reply or termination is legitimate when the work is complete or further progress is impossible. Do not reward tool calls for their own sake.

## 5. Two optimization tiers

### Tier 1 — speculative execution (use existing infrastructure first)

At a useful breakpoint, branch from a stable checkpoint. Retain the natural branch and explore a bounded set of alternatives (seeded sampling, activation steering, or a narrow textual reminder as a cheap competing approach). Run branches to the next syscall or halt. Choose a valid path according to independently checkable task state; do not simply choose the branch that emits any syscall.

Initially use this in an isolated simulator with mock task store and WRITE control. All branches have private state. Do not execute real side effects on unselected branches; the chosen action is dispatched once. Respect failures, duplicates, cancellation, and uncertain external receipts. A successful action must not be blindly retried.

This tier reuses replay, existing speculation and task-state infrastructure, but extra branches still consume compute and memory. Instrument that cost.

### Tier 2 — guarded forward-pass specialization

Discover reproducible interventions through Tier 1 and Socrates. Promote only those whose causal value, selectivity and cost are validated on held-out families. Represent interventions as vectors, subspaces or other supported operations rather than assuming a single neuron is an instruction.

Apply the intervention directly during a single neural forward pass, ideally in a small GPU-side kernel without per-token GPU/CPU synchronization. CPU remains appropriate for guards, scheduling and state checks; benchmark kernel launch or transfer overhead before deciding placement. Failed guards or invalid outputs deoptimize to the natural trajectory or Tier 1, without committing speculative side effects.

Tier 2 is the cheaper target, not yet a demonstrated speedup. Persistent weight/adaptor specialization is a later research question, distinct from temporary activation edits; preserve the original weights and verify collateral capabilities. No need to retrain Bonsai for the first tier.

### Readable simulation assembly (illustrative, not implemented syntax)

    .simulation abandoned_task_intent
    .replay long_job

    WATCH    layer14.l_out, @task_add.reader
    TRACK    intents
    BREAK    intent.abandoned

    CHECKPOINT decision
    FORK     natural
    FORK     steered
    FORK     random_control

    SELECT   natural
    RUN      until syscall | halt | limit

    SELECT   steered
    STEER    r14, @task_add.direction, alpha
    RUN      until syscall | halt | limit

    SELECT   random_control
    STEER    r14, @random_equal_norm, alpha
    RUN      until syscall | halt | limit

    COMPARE  trajectories, logits, calls, task_state
    VERIFY   arguments, constraints, progress
    COMMIT   best_valid_branch

In a causal study, retain all branch outcomes and grade them independently; choosing the best branch is a separate policy experiment. Preserve RNG/sampler state as far as supported, or compare equally seeded debugger-generated branches (not against an unrelated server RNG trajectory). The breakpoint must restore a position before the token computation being modified. Record intervention norm, layer, time, actual probe movement and resulting action. If no valid branch advances the job, report or fall back under a budget; never loop indefinitely.

## 6. Second level of speculation: tool results

After selecting and validating the syscall, start speculative prefill for predictable tool-return outcomes while the actual tool executes. The earlier normalized tool-response/cache speculation idea now composes with neural branch selection.

    SYSCALL  task_add, args
    SPECULATE success, @task_add.ok
    SPECULATE failure, @task_add.err
    PREFILL  success
    PREFILL  failure
    AWAIT    actual_receipt
    VALIDATE exact_prefix, actual_receipt
    COMMIT   matching_branch
    RECLAIM  discarded_branches

Use typed deterministic task-state receipts or normalized stable prefixes where appropriate. Matching a semantic success/failure label is not sufficient for KV reuse: token sequences and relevant cache/state provenance must match. Never fabricate a tool result or hide an actual failure. If neither prediction matches, fall back to real-result prefill. Context compaction, tool schema, model/backend and token history must be accounted for in cache identity. Track hit rates and costs, and avoid speculation on unpredictable responses unless the expected gain justifies it.

## 7. Neural symbol table and Diogenes

Extend the mapper to export reproducible, versioned runtime artifacts, not just accuracy summaries. An artifact should include:

- Model hash, quantization, backend, tensor, layer, token position, dimensions.
- Probe normalization, coefficients and score calibration (including abstention and unknown inputs).
- Candidate causal steering vectors/subspaces, stored separately from readout weights.
- Training/validation partitions, reference traces, score distributions, direction strength and norm, competing intents.
- Guard conditions, evidence, permissions, execution limits, fallback and invalidation rules.
- Positive and negative results, reproducible journal IDs, measured performance and memory costs.

Diogenes should test whether an apparent discovery survives matched counterexamples, alias changes, different positions and task families, random equal-norm controls, competing WRITE directions, removal or reversal, and unrelated capability tests. Include absent/irrelevant task tools, quoted tool calls, already-completed tasks, blocked tasks, and compound requests. A classifier's ability to read a representation is not evidence that steering that representation controls behavior.

Diogenes should also record failed optimizations as machine-readable knowledge. Socrates proposes and investigates; Diogenes tries to break; Specter specializes only what survives. A local GLM researcher can drive these tools through the existing structured command interface, but cannot rewrite the benchmark or approve its own discoveries.

## 8. Missing runtime infrastructure

- **Snapshots:** KV plus recurrent state, sampler, token position, context generation, task store, tool receipt ledger, and pending intent state. Bonsai's 24 recurrent-layer new_state tensors are not currently supported by Socrates. Establish replay-equivalence before claiming efficient cloning. Use shared immutable prefixes and copy-on-write where the backend permits; otherwise measure replay cost.
- **Multi-action simulation:** continue from a committed mock syscall through task ADD → UPDATE → WRITE → DONE → REPORT. Check state-machine correctness, invalid IDs, duplicates, partial success, failure and cancellation. No Bash needed for the initial study.
- **Deoptimization:** versioned guards, clean restoration, bounded fallback, exactly-once dispatch for selected effects where the tool supports it; reconcile uncertain receipts.
- **Scheduling:** choose how many branches to explore using estimated benefit, success probability, latency, memory, power and an explicit compute budget. Avoid doubling work by default.
- **Generational compaction:** retain task graph, constraints, evidence/provenance and unresolved intents as durable roots; preserve or promote needed exact working-set content; reclaim stale branches, finished task material and caches only when no longer reachable. Compare compaction strategies on factual retention, task completion, and cost. Probe drift before/after compaction is an auxiliary diagnostic, not proof of semantic retention.
- **Optimization registry:** guarded, versioned, auditable passes keyed by model, quantization, schemas, backend and validation evidence. Invalidate stale passes; expose CPU/GPU costs and maintain a kill switch.
- **Distributed execution:** future Yoga/Ryzen workers may run independent benchmark/search branches, using compatible model/checkpoint fingerprints. Do not assume economical cross-machine GPU cache transfer or split-model inference. Defer clustering until local economics are clear.

## 9. Research order and gates

1. **Read-only replay (next):** run the frozen reader on old long jobs; collect full score trajectories, including null/OOD cases and onset/decay relative to actual calls. Do not change the model. Establish if spontaneous intent evidence exists at all. Manually label a development subset and freeze an independent evaluation set. Retain timing, logs and the no-action cases.
2. **New indirect request families:** separate implicit request recognition from autonomous planning. Include controls in which ADD would be wrong, unnecessary, or superseded; freeze fixtures and grading before experiments. Do not repeatedly tune on the already opened eight families.
3. **Causal simulation:** compare natural, targeted, random equal-norm and competing-direction steering, plus one targeted reminder. Measure both neural trajectory and independent tool/task outcomes; compare with a removal/ablation test where meaningful. Select intervention parameters on development only. Require effect on held-out cases, low false interventions and no unacceptable collateral damage.
4. **State-machine and multi-action debugger:** replay exact tool receipts; simulate task lifecycle and bad inputs; demonstrate rollback and one dispatch per selected action. Assess full recurrent-state snapshot limitations and replay cost.
5. **Tier 1 policy:** run bounded speculative branches against matched compute-budget baselines, including simple extra sampling or targeted reminder. Profile quality, latency, memory and energy. Add tool-response prefill only after side-effect semantics and token-level validation are correct.
6. **Tier 2:** implement one guarded, GPU-friendly Specter pass only if the causal and policy evidence justifies it. Compare its cost to Tier 1, native forward pass and a simple CPU approach. Revert automatically on guard failure.
7. **Whole-system benchmark:** reproduce the original NetBSD benchmark unchanged, then compare baseline vs individual subsystems vs combined runtime on the same hardware/context/settings. Report quality and resource tradeoffs, not just tokens/s. Expand to longer real-world jobs and the aspirational Clojure blog only after simpler tests are sound.

Do not skip steps merely because the architecture is appealing. Stop if the prerequisite fails, document why and propose the next smallest test. No new runs commissioned by this document alone.

## 10. Counters and success criteria

Maintain original stock Bonsai reference and reference benchmark fixture checksums. Record model hash, runtime revision, hardware/backend, context, sampling seeds, budgets, task IDs and blinded grading criteria.

| Counter | Definition |
| --- | --- |
| Intent retirement | Committed valid operations / tracked candidate intents (also report coverage and state-label errors) |
| False intervention | Unnecessary, incorrect or harmful interventions / relevant opportunities |
| Rescue and spoil | Failed baseline tasks repaired; successful baseline tasks degraded (paired, with denominators) |
| Speculation hit | Selected/reused speculative paths / attempted paths; report cache-prefix hits separately |
| Deoptimization | Guard rejects, invalidated outputs, fallback and restore costs |
| Compaction survival | Independently verified facts/constraints and task progress retained; hallucinated facts counted |
| Useful work/token and joule | Verified benchmark progress per generated/processed token and measured energy, with definitions fixed |
| Performance | Wall-clock completion, prefill/decode time, GPU/CPU time, peak memory, copied/recomputed state, total wasted compute |

Report uncertainty and family-level sample sizes, not just seed-level percentages; distinguish task success from tool-call rate and measure unrelated controls. For NetBSD, compare to the original baseline on its original grading and budget; improvements in isolated probes do not satisfy that benchmark.

## 11. Intellectual lineage and aesthetics

Technical influences (analogies, not novelty claims): JVM/HotSpot, interpreter-to-JIT tiering, guarded specialization and deoptimization; generational garbage collectors, reachability and promotion; branch prediction and speculative execution; MapReduce/Hadoop and Presto's distributed/specialized execution; Unix process and syscall boundaries.

Conceptual influences: Socrates (guided inquiry), Diogenes (falsification and the lantern), **Mondrian** (segmentation, clear boundaries, state and context regions), **Pollock** (distributed, overlapping activation representations). Mondrian for the runtime structure; Pollock for the substrate. Classic JVM-era aesthetics are a project design preference, not a technical claim. Keep them even when the agent considers them irrelevant.

## Sources and status

- Gym repository: https://github.com/netoneko/gym
- Profiler and frozen intent evaluation: https://github.com/netoneko/gym/blob/main/docs/profiler.md
- Mapping implementation: https://github.com/netoneko/gym/blob/main/experiments/intent/map.py
- Socrates: https://github.com/netoneko/gym/blob/main/docs/socrates.md
- Earlier task atlas: https://github.com/netoneko/gym/blob/main/docs/task-atlas.md
- Earlier activation work: https://github.com/netoneko/gym/blob/main/docs/activation-paths.md

Sources reviewed during the discussion were main-branch files served directly by GitHub; a pinned current commit and the historical NetBSD benchmark numbers were not independently recovered for this brief. Preserve the repo's original evidence and identify the exact revisions when commencing work.

**Immediate scope:** finish the read-only replay, expand the test set, and validate causal interventions. Everything beyond that is a research road map, not a promise or a weekend implementation mandate.
