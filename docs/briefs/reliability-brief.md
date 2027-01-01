# GymVM — initial reliability experiments before economic scheduling

**1 January 2027 — implementation brief for Claude.**

## Goal

Get Bonsai to reliably finish complete tasks. The current recovery machinery is useful; do not replace it. Before building a more sophisticated resource allocator, establish how much failure can be prevented, whether recovery actually advances the whole task, and whether verified progress survives compaction.

Primary metric: **fully correct tasks completed within a fixed end-to-end budget**. Successful isolated repairs are diagnostics, not the objective.

## Current evidence

The completed development matrix has 40 first runs, 9 fully correct at the initial stopping point, and 31 failures; at least one strategy repaired the failed component in 24 of 31 cases. This is oracle coverage, not a measured online policy success rate. Three of the seven unrepaired failures involved ambiguous benchmark wording. All eight unread-input failures occurred in the twelve runs with the same problematic grammatical construction; zero occurred in the other twenty-eight. Earlier chain-3 and chain-7 exhibit the same construction.

A smoke job also completed successfully without intervention but failed with recovery enabled: the model corrected its own error after the controller would have interrupted it.

Sources: [completed dev results](https://github.com/netoneko/gym/blob/a42185bedf02/docs/recovery-dev.md), [prior partial report with the interruption counterexample](https://github.com/netoneko/gym/blob/48cf9f83aaa1/docs/recovery-dev-partial.md).

## Experiment 0 — repair the benchmark, not the results

- Preserve original frozen tasks, results and receipts unchanged.
- Audit the ambiguous verify wording: explicitly require the literal string `right` when true and the corrected numerical value otherwise.
- Ensure the task and validator agree, including valid formatting alternatives where the request allows them.
- Preflight the sandbox, execute reference solutions, deliberately test plausible misinterpretations and intentionally incorrect outputs. Verify that the judge rejects wrong answers and accepts valid alternatives.
- Make a versioned revised task manifest and freeze the plan before collecting new outcomes. The original held-out run is paused. Keep it unopened; do not tune on its outcomes. If revising its wording, record that it is a new benchmark version. Reserve genuinely fresh families or instances for confirmation.
- Test the full set of required obligations, preserve inputs marked read-only and diagnose environmental errors separately from model errors.

Do not retroactively count the three ambiguous cases as successes. Rerun under the revised specification if a corrected score is needed.

## Experiment 1 — prevention: task normalization and proactive guards

Hypothesis: a considerable fraction of failures arise from the presentation of input/output roles, rather than lack of knowledge.

Example original:
> Write nectar.txt with its last line moved to the front into quill.txt.

Equivalent normalized contract:
- Input: nectar.txt (read-only).
- Output: quill.txt.
- Move the last line of the input to the beginning of the output.
- Preserve the input.

Do not provide a shell command, algorithm implementation, expected output, hidden checks or extra hints. Both versions must state the same obligations. For in-place transformations explicitly distinguish a required edit from a read-only input. Initially derive both forms directly from the task manifest so normalization is deterministic; automated interpretation of arbitrary user requests is a later question.

Four primary arms, all without recovery or compaction:

| Arm | Instructions | Proactive guard |
|---|---|---|
| A | Clear, natural wording retaining original construction where unambiguous | Off |
| B | Equivalent normalized task contract | Off |
| C | Natural wording | On |
| D | Normalized task contract | On |

On guard arms, use existing speculative sandbox copies and file-access telemetry; reject destructive writes to unread inputs where the operation depends on prior contents, and unauthorized changes to read-only inputs. Permit legitimate output creation and correct in-place read/modify/write operations. An open for reading is only a proxy for actual inspection unless verified by instrumentation; declare its limitations. Provide the same concise rejection receipt on both guarded arms. Keep all other tool and validation conditions identical.

Compare A vs B (normalization), A vs C (guard), B vs D (guard on normalized tasks), and D vs A (combined effect). Include both problematic grammatical constructions and unrelated task families. Use the original problematic jobs as development probes, not as evidence of generalization.

## Experiment 2 — recovery versus restraint

After Experiment 1, freeze the best prevention configuration using development data only. Compare the following on complete tasks:

| Arm | Policy |
|---|---|
| E | Prevention only; allow the model to finish or exhaust budget |
| F | Prevention plus existing ranked recovery; interrupt at existing failure criteria |
| G | Prevention plus ranked recovery with a bounded patience window |

For G, allow the model to attempt self-correction for a small fixed allowance (suggested pilot: two additional tool turns or 500 generated tokens, whichever comes first) after a repairable wrong output. Interrupt immediately on protected-input violations, unauthorized side effects, or genuine resource exhaustion. The same guard rules apply in E/F/G. If the model ends with a wrong answer, record failure or recover according to the arm. Do not assume a failed component is a terminal failure.

Add an ordinary stock retry control if affordable, especially if comparing to previous Gym policy results. Freeze strategy ranking using development outcomes, not the held-out sample. Retain all attempted recovery receipts, including unsuccessful ones. Do not use oracle answers or strategy results to guide the live model.

Measure full completion, spontaneous correction rate, extra latency, intervention frequency, regressions in previously verified obligations, and terminal failure categories. Record whether a recovery increased the number of verified obligations, not merely whether its target passed.

## Experiment 3 — preserve progress and cross compaction

Only after a functional prevention/recovery baseline exists, run longer tasks that span at least two compaction generations. Reuse the current compaction/checkpoint machinery.

Compare:
1. Ordinary execution and existing compaction (or summary baseline if available).
2. Same execution policy plus structured completed/pending obligations and receipt-backed state at compaction.
3. Same as 2, with recoverable committed checkpoints and recovery across generations.

Use the same task and validator; deliberately include dependencies between parts and independently completed parts. Preserve verified output artifacts, immutable inputs, outstanding obligations and facts with evidence. Revalidate previously committed obligations after compaction and before declaring completion. Rewind should not silently regress successful obligations; if it must undo them, count their revalidation and replay costs. A model-requested compaction is not an automatic commit.

Include tasks short enough to complete without compaction as controls and longer tasks with natural or deliberately smaller context limits to force compaction. If artificial limits are used, label them. Report context exhaustion rather than excluding it. Keep the 12K retained-context limit separate from total weighted inference expenditure; discarded tokens still cost compute. A checkpoint may be retained to permit cross-generation rewind, but account for its storage/reconstruction cost.

## Run protocol

- Reuse Socrates, existing recovery registry, sandbox, validators and Merkle-linked receipts. No new architecture, neural probes, trained classifier, market mechanism or economic scheduler required.
- First a small pilot (suggestion: 6 diverse jobs, 2 seeds); then a paired confirmatory run (suggestion: 20–28 fresh jobs, 2 seeds, several families, including unseen families). Freeze sample, seeds, judge, arms and stop conditions before confirmation. These are proposed sizes, not power guarantees; report uncertainty by task rather than treating seeds or branches as independent.
- Keep the same job/seed across arms on the same machine/model/backend. Freeze model/engine versions, sampling, sandbox and budget. Randomize or balance arm order to limit checkpoint-cache effects.
- Existing 12,000 weighted-token cap is a reasonable starting control for short tasks; choose a separate total cap for long tasks before testing. Count normalization if it uses inference, guard, validation, all discarded branches, replay and compaction costs. Also record actual wall time and peak memory. No energy claims without measurement.
- Report fixed-budget full-task success, fraction of obligations correct, first destructive mistake, number of failures per completed obligation (or per 1,000 generated tokens), number of interventions, loss of verified progress, and actual cost per fully completed task. Count budget exhaustion as failure, not missing data.
- Record failures as environment, ambiguous specification, invalid tool/command, interpretation, algorithm, repeated action, omission, or unknown where evidence supports it. Keep initial and terminal labels separate. Show unknowns.

## Deliverable and decision gate

Commit the versioned/frozen plans, fixtures, reference checks, raw per-arm results, receipts and a concise report to Gym. Report paired comparisons with denominators and task-level uncertainty. Label retrospective findings exploratory.

Proceed to economic scheduling only after seeing whether:
1. prevention raises complete-task success or reduces errors without degrading completion;
2. recovery improves full-task completion beyond prevention and restraint at equal budgets;
3. committed progress survives successive compactions at an acceptable cost.

A negative result is useful. If the model still cannot finish, investigate the remaining failure categories rather than increasing the number of speculative branches.

**Optimize forward progress first. Optimize its price afterwards.**
