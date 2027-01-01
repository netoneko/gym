# Gym / Icarus — combined recovery benchmark

**2027-01-01 — handoff for Claude.**

## Objective

Find out how capable Bonsai can be with the improvements we already have: corrected Meow, deterministic context management and Socrates-guided recovery. Rerun our earlier benchmarks with this combined configuration. This is an exploratory capability run, not another factorial experiment. Do not spend the first round rebuilding old baselines.

## Configuration

- Bonsai 9B Q2_0, Yoga under Akuma where practical; keep the established sampling settings and benchmark-specific fixtures, seeds, graders and deadlines.
- Latest Meow with the batched tool-receipt fix (all results of one assistant turn delivered together), bash, python, write_text, read_file, edit_file and tasks.
- 24,576-token context, deterministic compaction at 75% occupancy, targeting 50% with the existing four-recent-exchange retention policy and 2,048-token generation reserve. Never invoke model-generated summaries. Keep the full journal and file provenance; no silent context truncation.
- Enable Socrates recovery through the existing registry. Use the actual implementations, not renamed strategies. Integrate Meow file-tool replay and deterministic compaction state where needed; verify live/replay parity before running the combined configuration.
- Use the existing per-benchmark budgets; for Errands, start with the established 600-second deadline and 60 normal requests (count discarded branches too). All recovery, supervisor inference, restores, compaction and tools count towards the total task deadline. Report cap exhaustion; do not extend a deadline to rescue a run.

## Recovery

Run normally until observable evidence warrants intervention. Do not interrupt healthy progress simply because context grows or a tool is repeated once. Start with the existing failure-specific rule and let GLM/Sol select among eligible strategies and checkpoints in difficult cases, if their seats are ready.

| Observable failure | Initial candidate |
|---|---|
| Repeated command and identical receipt, no progress | Rewind to before the loop; retry or widen sampling |
| Wrong output supported by a real check/error | R6: observed failure facts; R7: alternate algorithm |
| Write over unread input | R5: guard, then re-read if necessary |
| Failed exact-edit precondition | Read current file, then retry |
| Repeated failed approach | R2: rewind before that approach, retaining prior valid work |
| Evidence missing/stale after compaction | Recall previously observed receipt or adjust retention; never fabricate it |

The failure signals are candidate heuristics, not validated predictors. No hidden grader hints, expected outputs, direct solution injection, or supervisor edits. Visible checks and ordinary tool receipts may be used. The supervisor may choose where and how to retry, not perform the task. If supervisors are not ready, run the deterministic rule first and report supervised results separately rather than implying they were used.

Preserve model state/prefix, sandbox, task list, read history, memory ledger and receipts at each eligible checkpoint. Restore them together on rewind. A live sampling switch is not a rewind. Never allow abandoned branches to leak filesystem mutations. For web tasks, restrict rollback to replayable/read-only operations; prevent duplicate external side effects and disclose unreplayable state. Use at most eight attempts per failure within the remaining shared task budget. Accept branches on observable evidence, not hidden grading; final grading stays independent.

## Benchmark order

1. Local Errands: all six tasks, then all 12 Errands including web.
2. LOCA-bench: reuse the previously evaluated subset, original task definitions, tool surface and deadlines where compatible; document any tool-surface change needed for recovery.
3. Earlier Terminal-Bench subset: same tasks, environment and official checks.

Run earlier seeds first, report matched historical results as descriptive comparisons only (old harness bugs, context settings and machines may confound them). Do not reuse prior defective runs as clean baselines. Freeze task lists and policy/version before the round; if tuning from failures, version the new configuration and keep exploratory cases apart from fresh confirmation.

Prioritize the failed meeting errand as a Socrates integration smoke, not a held-out result. Latest run found all five intervals but emitted endpoints one minute early; its checker exposed the mismatch at request 10 (~152 s). Try rewinding to before the original approach or to the verification receipt. The supervisor must infer the discrepancy from the trace, not be told the fix.

## Record and report

- Strict completed-task success, artifact correctness and partial checks (separately); use the unchanged grader.
- Wall time, requests, tool calls, prefill/decode, compaction frequency/latency, context peak, repeats, discarded inference and supervisor overhead; include failures and timeouts.
- Number of interventions, strategies/checkpoints chosen, rewind distance, successful local repairs, regression of prior work, and complete-task success after recovery.
- Store all branches in the existing receipt/Merkle journal with parent checkpoint IDs, state hashes, strategy, seed, costs and outcome. A successful local repair is not a solved task.
- Render a few actual execution trees: original failed path, rewind point, rejected branches, selected continuation and final outcome. Clearly label if a branch only passed the failed component rather than finishing the task.
- Report right tasks per minute including all costs. Keep the raw results and configuration hashes committed.

## Scope

One combined capability configuration first. No new models, harnesses, speculative inference redesigns, or broad parameter sweeps. The aim is to see how far Bonsai can get now. If results are promising, isolate the contribution of deterministic compaction and recovery in a later matched experiment.

References at Gym main `d7e2e3b`: [corrected Meow baseline](https://github.com/netoneko/gym/blob/d7e2e3b/docs/batched-results.md), [deterministic compaction](https://github.com/netoneko/gym/blob/d7e2e3b/docs/deterministic-compaction.md), [guided recovery plan](https://github.com/netoneko/gym/blob/d7e2e3b/docs/plan-icarus.md), [recovery data](https://github.com/netoneko/gym/blob/d7e2e3b/docs/recovery-dev.md).
