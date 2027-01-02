# Gym: early semantic intervention and rule placement
**2027-01-02 | Yoga GPU | experiment handoff for Claude**

## Goal

Find out whether the worker's semantic errors are detectable and repairable *before* it executes the first wrong action, and whether the improvement from GLM's targeted corrections is due to relevance or message placement.

Do not expand Sage's architecture yet. Use the existing runner, Socrates checkpoint machinery and receipt format. Read `AGENTS.md` and the latest main first; this brief is based on `431789f`. Keep these experiments separate from the ongoing Ryzen watchdog/error(reason) work.

## Motivation

- In `docs/glm-debug.md`, GLM found 26/26 known wrong runs and left 9/10 correct runs alone. Targeted corrections increased successful retries from 19/81 to 53/81. Twenty of 27 diagnosed issues originated in turn 1, four in turn 2. This was a failure-selected retrospective experiment, not prospective detection.
- In `docs/rules.md`, four generalized rules on 60 unseen tasks increased correctness from 78/120 to 84/120 (17 saved, 11 spoiled; sign test p=0.34). No compelling generalization.
- In `docs/execution-protocol.md`, compulsory done discarded correct work, and LFM3 never called it in 45 runs. No more forced termination.
- In `docs/stabilization-completion.md`, Bonsai failed to reliably detect other executions' mistakes, but GLM could. Correction quality and timing still need testing.

## 0. Simplify the protocol before the experiments

Remove `done()` / `done(result)` from the available worker tools, schemas, system prompt and completion contract for **all measured arms**. A normal response without a tool call is a candidate final answer; ordinarily it terminates the run, except for the explicitly assigned review arm. No rewind solely because a response contains no tool call.

Do not add `error(reason)` to this experiment. Hold existing malformed-call handling constant, and do not introduce new watchdogs, compaction tuning or branching strategies. Leave unrelated historical runners and the separate Ryzen experiment reproducible. Do not remove old evidence. Add scripted regression checks for tool-free final answers, valid calls and malformed calls; record the change in the new runner's plan and hashes.

## 1. Prospective semantic review

### Dataset and setup

60 new short NL2Bash-style tasks, not used in nl3, protocol, rules, GLM-debug, stabilization or earlier batteries. Follow the existing shuffle/fixture methodology. Freeze task IDs, fixtures, accepted interpretations, reference solutions and graders before any measured run. Test reference passes and untouched fixture fails where applicable. Include read-only queries and mutations; tag explicit recursion versus ambiguous scope, path/filename reporting, multi-clause requests and other families before results are seen. Do not choose failures retrospectively.

Run Bonsai 9B and LFM3 1.7B, Yoga Vulkan, model hashes and settings as in the latest comparable experiments (verify current quantizations, model-specific chat templates; 24,576 context, 300 s worker budget, seed 1, temperature 0.7, top-p 0.8, existing thought limit). Same baseline prompt and tools across arms except injected review feedback. One GPU worker at a time; no competing GPU workloads.

### Arms

| Arm | Policy |
|---|---|
| A | Baseline: no reviewer. |
| B | GLM reviews first proposed actionable turn before its calls execute; targeted correction if rejected. |
| C | GLM reviews candidate final answer and receipts; targeted correction if rejected. |
| D | Both B and C, with independent review decisions. |
| E | Matched neutral rewind: at the same initial proposal rejected in B, rewind and regenerate with the same retry seed but without GLM's correction. |

If the first proposed turn has no tool call, record that outcome; do not force a call. Route it to the final review only in C/D. In B/E it terminates normally. Record these separately.

For first-action review, GLM sees the task request, the proposed tool call(s) and arguments, and minimal context the worker actually had. No private grader, reference answer, later receipt, or hidden knowledge of whether this task succeeds. In multi-call turns review the entire batch before executing any call. Use a structured verdict: accept / reject / unsure, with a concise reason and, for reject, a proposed *generalizable corrective instruction*. Unsure means accept for execution while logging uncertainty. No command execution by the first-action reviewer.

On rejection, preserve the rejected proposal in receipts, rewind to immediately before generation and inject the corrective instruction as a runtime note at the last message position. Regenerate once with a predetermined retry seed. The rejected calls must not have executed. Do not keep asking GLM until it accepts. Enforce one early and one late intervention maximum per task.

Final review: GLM gets the request, final answer, tool receipts and before/after evidence available to the runtime, not grader output or reference solution. Allow bounded read-only inspection in an isolated copy if the existing reviewer supports it; log time and commands. On rejection identify the earliest actionable mistaken turn, inject a correction and resume from that checkpoint. **Runtime context rewind is not filesystem rollback.** Preserve actual world state and report changed paths; never silently undo external side effects or replay destructive commands. If a checkpoint cannot be safely resumed, log it and continue from the current state with the correction. One bounded correction attempt, using remaining worker budget; then grade what actually exists. No forced final tool.

E is conditional on B's rejection of an identical proposal, not an unconditional restart of every task. Use the same retry seed, checkpoint and unchanged starting state. If baseline proposals differ across copies, record divergence; do not claim matched counterfactuals. Use a neutral note if the message position must be retained; freeze the note before measurement. Record no-op branches; if sharing exact identical prefixes/outcomes, retain provenance and report logical branch count vs physical model runs. Never share post-intervention outcomes unless genuinely identical.

### Reviewer leakage and budgets

GLM is a reviewer, not an alternate solver. Return only a corrective principle to the worker. Keep the full diagnosis separate. Reuse the existing correction leakage filter (commands, paths, filenames, literal answers, etc.), manually audit all accepted hints for method/answer leakage, and report results both with and without suspect hints. Do not quietly replace a refused hint with a hand-written solution; record the rejection and fall back to no correction.

Freeze reviewer model/version, exact prompts, timeout, token limit, retry policy and GLM API budget before running. Suggested: 30 s/1,024 output tokens for early review; 60 s/2,048 for final review; expose actual provider limits. Charge all reviewer time, retries and discarded generation to end-to-end cost. Keep a 300 s worker budget across the original and resumed generation combined; separately report total end-to-end elapsed time including reviews. A reviewer timeout/invalid verdict abstains, and the original proposal/result remains eligible for normal handling. No hidden additional task attempt.

### Primary comparisons

- B vs A: does prospective first-action intervention help on fresh tasks?
- B vs E, among matched rejected proposals: does the corrective content beat resampling?
- C vs A: is final review worth its latency and cost?
- D vs B and C: does combining reviews add value?

Do not claim a rejected first action is necessarily a mistake just because A later fails; label first-action semantic errors separately via blind review of request and proposal. Report reviewer precision/recall against those labels, abstentions, and performance on previously correct outcomes. Measure whether the regenerated action changes scope, target, method or other semantics, not merely command spelling.

## 2. Placement vs relevance

Use a separate frozen batch of 60 fresh tasks, or if Yoga time is constrained, reuse Experiment 1's frozen set **only** with no post-hoc rule writing and disclose the reused baseline. No tuning the four rules after inspecting Experiment 1.

Use exactly `experiments/rules/rules.txt` from main (the four frozen rules):

- Files in, under or of a folder include those in its subfolders, unless the request limits it to the top level.
- If a part of the request would have no effect the way you read it, you have read it wrongly. Read it again.
- Say only what an output shows, and copy names exactly as they were printed.
- Before you answer, hold the output against every word of the request.

| Arm | Condition |
|---|---|
| A | Baseline. |
| B | All four rules in the system prompt, in the original position from the previous rules experiment. |
| C | Identical text injected as a runtime note immediately before the first generation, after the request (no duplicate system rules). |
| D | GLM selects the relevant rule(s) from the four, or none, based on request only; inject at the same position as C. |

GLM selection returns rule indices, not rewritten instructions or fresh hints. It does not see a proposed action, receipts, task outcome or grader. Log selections. D vs C tests selective relevance (also changes instruction length); B vs C tests placement as implemented (message role may also differ; document the exact template). If practical, add a predeclared neutral note or token-matched sham condition later to distinguish recency from message framing, but not at the expense of the primary arms.

No dynamic GLM diagnosis in this experiment, and no rule reinjection on later turns. Same seed/budget/model/settings as Exp 1.

## 3. Yoga execution order and time

Yoga alone can run both experiments sequentially. Prioritize Exp 1. The full design is up to 1,080 logical worker runs (60 x 2 x 5 plus 60 x 2 x 4); identical prefixes and matched no-op branches may reduce actual work. Based on prior mean worker times, this could take many hours before GLM costs. Do not promise a two-hour finish.

1. Update runner and protocol, validate scripted tests; smoke test both models on excluded tasks and one real GLM call.
2. Freeze both task lists, prompts, settings, review policies, retry seeds, run order and analysis plan.
3. Run first 20 tasks of Exp 1 across both models and **all five arms** before going further. Interleave/randomize arms with a fixed recorded schedule; E depends on B so respect that dependency. Save preliminary results only; no threshold or prompt adjustments based on them.
4. Continue to 60 matched tasks, then Exp 2 in complete matched blocks of 20. If time permits, repeat with independent seed on a prespecified subset or the full batteries, kept separate from the primary seed.
5. If the run is interrupted, commit completed matched blocks and list missing arms; resume from the frozen plan rather than dropping slow or failing tasks. Keep incomplete tasks out of paired comparisons but report them and their costs. Count genuine timeouts as failures, infrastructure errors separately.

## 4. Measurements and decision criteria

Primary: correct complete result according to blind reading; strict existing grader secondary. Separate ambiguous cases, partial correctness, wrong answers, no answers and infrastructure faults. Blind reviewer to model, arm and GLM verdict wherever feasible. Freeze readings before unblinding. Include all tasks in denominator for fixed-budget success; report conditional recovery separately.

For each model and arm:
- paired saves/spoils vs matched baseline; exact paired sign/McNemar test and effect size with uncertainty (exploratory, do not call a small difference established);
- review/reject/unsure counts, blind first-action error labels, false positives/negatives, correction success;
- total worker and GLM input/output tokens, prefill/decode, tool time, review latency, discarded work, end-to-end wall time, available API cost and seconds/cost per correct result (including failures);
- counts of early/late interventions, actual rewind points, task family and changed semantics;
- record final grader discrepancies and any hint leakage.

A useful next-step result is more saved than spoiled on fresh tasks, a meaningful paired improvement over the neutral rewind, and acceptable seconds/cost per success. No default-policy change from a noisy small block. If improvement is confined to tasks with an existing obvious interpretation error, preserve those labels for a future Specter activation study; do not train or evaluate a detector on these same tasks without an independent holdout. If B fails but C works, keep review late. If neither works, revisit the evidence available to the judge rather than adding more retries.

## 5. Deliverables

Follow Gym's AGENTS.md. Record benchmark invocations, model/runner revisions, actual commands and hardware. Commit the plan and hashes before measured runs. Preserve raw receipts, proposals (including rejected ones), reviewer inputs/outputs, code, blind labels, keys and per-arm rows. Suggested new paths: `experiments/semantic-intervention/`, `evidence/semantic-intervention/`, `docs/plan-semantic-intervention.md`, `docs/semantic-intervention.md`; use repo conventions if different. Do the same for placement. Maintain reproducibility and report every departure from frozen plan, including bugs and affected cases. Run applicable unit tests and repository checks. Push preliminary complete blocks as they finish and final report when done.

**Working hypothesis, not a result:** small models settle on a mistaken interpretation early, so targeted evidence or guidance before action may be cheaper than detecting thrashing later. We are testing whether that hypothesis has prospective predictive power.

**Do not require done(). Do not force a tool call. Do not mistake a valid tool call for semantic correctness.**
