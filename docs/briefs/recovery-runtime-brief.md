# GymVM: recovery runtime and strategy benchmark

**Date:** 2027-01-01
**Objective:** Build the recovery machinery now, then measure which runtime interventions improve small-model reliability per unit of compute. The primary target is Bonsai, using the existing Sage/Socrates tooling on Ryzen. Keep model-specific parameters explicit.

## 1. Evidence and motivation

Existing Gym experiments (main as of fe28812bee43) establish a useful starting point:

- Rewind study: 400 attempts across seven selected failed runs. None of 56 attempts from halfway through a command recovered the correct first write. Earlier positions sometimes worked. Results vary substantially by job.
- Temperature study: 336 new tries alongside 112 stock tries. Correct first writes: stock 37/112, cold 34/112, hot 33/112, wide 39/112. No intervention demonstrated overall superiority. Cold did particularly well on chain-7 (15/16 vs 9/16 stock) but poorly on chain-2 (0/16 vs 4/16).
- Activation study: five tested layers did not beat inexpensive execution telemetry. Number of inspections scored 0.72 in within-place discrimination, versus best layer 0.69 at the close of the thought. Do not make activation capture a dependency.
- Two exploratory failure phenotypes: on chain-3/7, inspection before modification correlated with 87/98 correct first writes, whereas immediate modification produced 0/97. The current inspection proxy is a non-writing command, not proof of a relevant file read. On chain-9, 75 tries with inspection still issued the wrong command.
- Time-of-day in tool output invalidated exact replay for 29/400 attempts. Reproducibility needs external-state control, not merely a seed.

These are selected failures and first-write outcomes, not general task success. Use these traces for development, not as the confirmatory test set.

Sources:
- https://github.com/netoneko/gym/blob/8105f68b1432/docs/back.md
- https://github.com/netoneko/gym/blob/40b1b14f08f5/docs/warm.md
- https://github.com/netoneko/gym/blob/fe28812bee43/docs/trace.md

## 2. Build the complete machinery first

Do not create eight mutually incompatible experiment runners. Add a small shared control layer, preferably Shriek as a Python wrapper over current Socrates commands. Inspect the current interfaces before implementing; reuse lab.py, existing sandboxing, state reuse, validators and receipts where possible. Extend Sage/Socrates only where the wrapper cannot provide the required primitive. No new neural classifier or Lisp interpreter is required initially.

Components:

1. **Strategy registry:** versioned, machine-readable definitions of checkpoint selection, sampler configuration, prompts, guards, verification requirements, stop conditions, and allowed state promotion. Strategies compose; the registry defines their semantics.
2. **Task classifier:** a deterministic initial classifier using task properties, obligations and runtime telemetry. Allow unknown/mixed groups. Later classifiers implement the same interface.
3. **Recovery controller:** ranks eligible strategies, enforces shared budgets, records decisions and reranks after observed failure. Unknown failure defaults to a bounded baseline policy, not infinite retry.
4. **Checkpoint manager:** references existing inference checkpoints, prompt/token prefixes, sampler configuration/state and recoverable sandbox state. Rewinding restores model AND environment state or explicitly declares replay limitations. External effects that cannot be rolled back must be blocked or isolated.
5. **Fact store:** typed, scoped, provenance-linked facts and outstanding obligations that survive rejected branches when explicitly promoted. Raw branch reasoning does not automatically enter subsequent contexts.
6. **Receipt journal:** append-only records for execution, recovery, promotion and compaction (see below).
7. **Compaction manager:** model may request compaction; controller validates readiness and creates a new committed generation. This is a separate transition from ordinary rewind. Keep retrievable parent checkpoints during experiments.
8. **Budget/accounting:** one aggregate per-task ledger across all attempts, including discarded branches, prefill, checkpoints, classifiers, validators and compaction.

Controller sketch:

    state = load_checkpoint(initial)
    strategy_history = []
    while remaining_budget():
        features = observe(state, task, strategy_history)
        strategy = select_eligible_strategy(features, remaining_budget)
        restored = restore(strategy.checkpoint)
        branch = execute(restored, strategy, promoted_facts, remaining_budget)
        outcome = validate(branch)
        append_receipt(branch, strategy, outcome)
        if outcome.task_complete:
            commit(branch)
            return success
        if outcome.validated_progress and policy_allows_compaction(branch):
            commit_compaction(branch)
            state = new_generation_checkpoint
        else:
            promote_only_verified_facts(branch, outcome, strategy)
            discard_uncommitted_effects(branch)
        strategy_history.append(outcome)
    return budget_exhausted

This pseudocode describes behavior, not an existing API. Progress commits are optional and explicitly instrumented. A validator may be unknown/inconclusive; this is not a success.

## 3. Initial strategy registry

| ID | Intervention | Primary question |
|---|---|---|
| R0 | Fresh seed, stock sampler; restart from task/recovery checkpoint | What does ordinary retry achieve? |
| R1 | Rewind to an eligible shallow reasoning landmark | Can inexpensive local recovery work? |
| R2 | Rewind to an earlier approach boundary | Is the plan itself the problem? |
| R3 | Fixed rewind landmark, cold sampling (0.2, top-p 0.8) | Does narrowing reinforce a good approach? |
| R4 | Fixed rewind landmark, wide sampling (1.2, top-p 0.95) | Does diversity reach complementary successful outcomes? |
| R5 | Hold write until required input is verified read; request missing inspection | Can a deterministic guard eliminate an execution-order error? |
| R6 | Fixed rewind landmark, promote a verified failure fact | Does retained negative evidence prevent recurrence? |
| R7 | Fixed rewind landmark, supply an alternative high-level strategy | Does replanning solve systematic errors? |

Stock is temperature 0.7, top-p 0.8, with existing sampler ordering pinned. Hot (1.2, 0.8) may be a diagnostic extra arm to separate temperature from top-p. Compare sampling arms against control at the SAME checkpoint; otherwise rewind depth confounds the result. Freeze the checkpoint rule (e.g., start of failed turn, or recorded mid-thought token boundary for R1) before measuring. Use only eligible checkpoints; log ineligibility rather than silently substitute one. Rewind landmarks must be available to the actual controller at decision time. Do not use future successful outcomes to identify the rewind point.

R5 should ideally instrument actual relevant reads/writes, including redirects and indirect tools, rather than trust the command's text. Until coverage is reliable use a controlled tool subset and label unsupported operations. Do not require pre-reading files that the task explicitly creates or replaces independently of old content.

R6 promotes facts, not speculative diagnoses (e.g., "candidate output failed invariant X"). Facts must be supported by permitted runtime observations, not hidden benchmark solutions. R7 uses a frozen task-class strategy template or bounded replanner; count all replanning cost and forbid answer leakage.

## 4. Receipts and compaction

Minimum receipt fields:

- Schema version, task/family ID, generation ID, run/branch ID, parent receipt hash and checkpoint ID.
- Model/quantization, engine build, sampler config/order, seed, strategy version, eligibility/features and selection reason.
- Input and environment manifests; tool arguments, exit status, normalized output hash, raw output reference; observed read/write sets where supported.
- Outcome, validator identity/version, failure category or unknown, token usage, wall-clock time, checkpoint/replay/validation costs and remaining budget.
- Promoted fact IDs, evidence references, scope and status; compaction receipt includes retained and dropped obligations/facts, reasons and pre/post state identifiers.

Start with canonical serialized receipts and content-addressed blobs. Parent hashes form a provenance graph across branches and generations; optional batch Merkle roots can be added without changing receipt semantics. Hashes establish integrity relative to trusted anchors, not correctness. Store bulky artifacts by reference. No Bloom filters, consensus mechanism or full activation storage needed.

Compaction should be a request/validate/commit protocol:
- Check pending side effects and unresolved obligations.
- Preserve verified task progress, necessary facts, unresolved work and structured references.
- Generate the new context and snapshot its corresponding state.
- Retain the parent checkpoint and snapshot for experimentally reversible compaction.
- Commit only after consistency checks pass; otherwise retain the previous generation.

Make compaction support available from day one, but disable it in the isolated recovery benchmark; enable it in a separate integrated benchmark. This distinguishes the impact of recovery from information loss introduced by compaction.

## 5. Frozen experimental plan

**Stage A: integration and smoke test.** Existing seven failed jobs, including chain-5/7 and chain-9/11. Verify receipt validation, branch isolation, restoration, deterministic replay and guard coverage. Detect clock, RNG, locale, filesystem ordering, external network and concurrency variance. Record differences; do not discard unsuccessful seeds. Freeze configuration, seeds and judge before confirmation.

**Stage B: intervention benchmark.** Build fresh tasks spanning several families (input-dependent transformations, command/algorithm selection, multi-file operations, multi-step obligations, verification and long tasks). Include easy and hard cases and no-recovery controls. Suggested pilot target: 24 independent task instances across at least six families, two initial seeds each. Run one paired attempt per eligible strategy at each reproducible failed checkpoint; expand to four recovery seeds per arm if time permits. Report actual sample counts, including initially successful tasks, failures, ineligible arms and timeouts. Seven historical jobs remain development data. If necessary, split the fresh tasks into training/validation and untouched test families before collecting outcomes; if too few families, collect more before making generalization claims.

**Stage C: strategy selection.** Use response profiles from development/training only. Compare:
- no recovery, same total task budget;
- ordinary retry with stock sampling;
- uniform random eligible strategy;
- best fixed strategy chosen on training data;
- fixed ranked portfolio;
- online rule-based ranking updated by runtime evidence and recovery receipts;
- learned classifier only if held-out results warrant it;
- offline oracle as a descriptive upper bound, never an executable policy.

Evaluate under shared end-to-end budgets. Suggested budget grid: one, two and four baseline-attempt-equivalent inference budgets, with identical wall-clock caps per comparison. Set concrete token and time caps after a separate pilot, then freeze them. Include every attempted branch, replay, compaction, policy and validator cost; cached versus uncached modes should be reported separately or held fixed. Avoid treating equal numbers of retries as equal compute.

**Stage D: integrated compaction.** Use longer tasks requiring at least two compactions. Compare fixed recovery policy with compaction disabled (where context permits), ordinary summary compaction, and receipt-based task-state compaction, under comparable resources. Inject recoverable failures before and after compaction. Test cross-generation rewind and missing-obligation detection. Report context exhaustion rather than dropping those cases. Never allow a failed branch's unverified claims to become committed facts.

### Metrics

Primary: fully correct tasks within the fixed end-to-end budget. Use independent deterministic validators wherever possible. First correct write is secondary, not equivalent to completion. Report first-attempt success, conditional rescue, completed obligations, regressions, timeout/abandon rate, p50/p95 time, total prefill/decode tokens, checkpoint overhead, memory, recovery amplification and completed tasks per hour. Measure energy if available; otherwise label it unavailable rather than infer it from token counts.

Use paired comparisons at matched task/seed/checkpoint, aggregate by independent task/family, and report uncertainty at task level. Do not treat hundreds of branches from seven jobs as hundreds of independent tasks. Predeclare the primary comparison (ranked controller vs ordinary retry at a fixed budget) and label additional slicing exploratory. No claims of superiority absent held-out support.

## 6. Deliverables

- Shared controller and versioned registry in the existing Gym/Socrates workflow, with focused tests for restore, guards, budget exhaustion and receipt integrity.
- Frozen plan, task manifests, machine-readable receipt journal and compressed per-attempt results, plus tables and plots.
- Recovery matrix by task and strategy, costs alongside success, and policy performance on held-out families.
- Compaction generations benchmark with explicit provenance and retained/lost obligation checks.
- Brief report: what works, for which jobs, at what cost; negative results and next steps. Keep exact commit/config/commands needed to rerun.

Suggested locations (adapt to existing conventions): experiments/dogfood/ for wrapper and runner; docs/plan-recovery.md for frozen protocol; evidence/recovery/ for results; docs/recovery.md for conclusions. No need to create parallel implementations if current code already supplies these facilities.

## 7. Decision criteria

The runtime is useful if ranked recovery increases fully completed tasks under an identical total budget, compared with ordinary retry, without unacceptable side effects or latency. A guard that prevents specific errors is a win even if it does not solve every class. A strategy that succeeds occasionally but costs more than its alternatives should be deprioritized. A reliable negative result is useful data.

The goal is not to maximize the number of branches, or to make the aggregate system appear reliable at any price. It is to maximize useful work per unit of compute, while keeping recovery and compaction auditable.

Build the infrastructure together; test the mechanisms separately and together.
