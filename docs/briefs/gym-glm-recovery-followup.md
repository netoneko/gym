# Gym — simplified protocol, GLM debugging of fresh failures
2027-01-02 | follow-up handoff for Ryzen (or available GPU)

## Intent

Apply the conclusions from the execution-protocol experiments, then test whether GLM can rescue the failures of **both LFM3 1.7B and Bonsai 9B**. Do not modify the frozen semantic-intervention and placement experiments running on Yoga. Use the existing Socrates checkpoint and receipt infrastructure. Read AGENTS.md, latest main and the relevant reports first.

The prior GLM debugging run (docs/glm-debug.md) raised selected-case retry success from 19/81 to 53/81. We need an independent replication on newer failures, with no compulsory terminal tool, and separate evidence about when stopping would have helped.

## 1. Protocol adjustments

For the new runner/default worker execution policy:
- Remove done(result)/done() from prompt, tools and completion enforcement. Do not require an artificial final tool or rewind merely because the model replies in words.
- A normal tool-free answer is a candidate completion; accept it by default unless an explicitly enabled independent reviewer rejects it.
- Do not expose error(reason) in the short-task worker protocol. Leave its long-task use an untested hypothesis, not a default.
- Disable unconditional turn-count watchdog/restart (W2). A long run is not proof of failure. Keep existing hard resource limits and normal protocol/tool error handling.
- Keep the per-token watchdog experimental, not default, and separate from measured recovery arms. The offline estimates suggested 1,024 no-call tokens for Bonsai and 2,048 for LFM3 but live recovery is unproven.
- Preserve the older runners, frozen plans and evidence. Do not remove their tools retroactively. Add scripted checks: ordinary answer accepted; valid call executed once; malformed call handled; checkpoint restoration has unique receipt IDs; no action replay or implicit file rollback.

No new architectural layers. An independent result checker is a runtime policy, not a worker tool.

## 2. GLM-debug fresh failures

### Cases

Start with the unmodified/plain runs in the already committed fresh 60-task rules battery (evidence/rules), not the old 18-task GLM-debug battery. Blind human correctness labels give 27 failures of LFM3 and 15 failures of Bonsai, including 10 tasks both failed. Verify against the committed labels and exclude infrastructure faults only, recording them. The set has 42 model/task failure cases, not 42 unique tasks.

Prefer all cases. If time is limited, freeze a deterministic stratified first block (e.g. 8 shared failures across both models, plus 4 unique failures per model) before examining individual receipts, then complete the remainder. Add a random 8 right controls per model from the same battery. Do not tell GLM which are controls or that most cases are failures. Once the new Yoga baseline is complete, repeat on its untouched A-arm failures as an independent held-out replication; do not blend it with corrected arms.

Reuse prior receipts and original model settings; report hashes, seeds, templates, context, hardware and any runner differences. Use fresh isolated fixture copies and verify the replay matches the starting checkpoint, including initial observations and world state; log divergence rather than calling it matched.

### Diagnose

GLM gets the original request, complete calls/results, before/after evidence, candidate answer if any, and bounded read-only inspection of disposable copies. No grader, reference answer, hidden tests or correctness labels. Ask for:
- correct / incorrect / incomplete / uncertain;
- earliest actionable erroneous turn, or none;
- failure kind (wrong scope/interpretation, wrong method, missed evidence, output error, missing step, capability gap, already done, execution fault, other);
- evidence for the diagnosis, confidence;
- one concise corrective instruction that teaches a principle without solving the task.

Use existing leakage filter and keep diagnoses separate from worker hints. Audit hints for task-specific commands, paths, literal answers or solution disclosure; report separately. No human replacement of refused hints. Track GLM time and cost including filter retries. Use frozen reviewer prompts/version and a bounded timer (suggest the existing 60s final-review budget and 4 read-only looks). Unknown/no verdict is an abstention, not a forced retry.

### Repair arms

For each valid diagnosis pointing to an error, preferably use three matched new seeds (e.g. 101, 102, 103), same model and checkpoint, same starting world state:
- **P (plain):** rewind to just before the identified turn, new seed, no instruction (or exact frozen neutral note).
- **G (guided):** same replay and seed, GLM's filtered corrective instruction immediately before regeneration.
- **F (forward, optional second stage):** keep the final state, apply the same instruction and allow correction without rewind. Use same remaining budget as P/G. Run on prespecified subset or all, not only cases G wins.

P controls for fresh sampling; G tests targeted semantic intervention. F tests whether rewinding actually helps. Neither arm receives the model's hidden grader result. Use a fixed 150s repair budget per attempt first, as in the former GLM debug test; count the original task, GLM and repair in end-to-end costs. Report repair-only costs too. Do not conflate these retrospective replay repairs with a real online runtime that has only its leftover budget.

Real context rewind does not undo world state. For offline experiment P/G restore isolated snapshots or replay from fresh copies. In live-style F do not undo external side effects or rerun completed mutations blindly. If state cannot be reproduced safely, record the mismatch. If GLM labels a right control incorrect, run the same recovery arms and count spoiled results. If GLM accepts a failed case, report missed recovery opportunity. Report all selected cases in diagnosis denominator.

### Analysis

Blind human read of final answer + actual files, model/arm hidden; old strict grade as secondary. Separate exact correctness, partial, wrong, no answer, infrastructure errors and leakage. Seal labels before key reveal. For matched P/G report wins, losses, paired intervals and exact sign test; cluster by original case/task for repeated seeds (do not treat every seed as independent). Also:
- diagnosis recall on failures, false alarm rate on correct controls, abstentions;
- earliest mistaken turn by model and failure type;
- correct retries per case, per model and per second, plus GLM-inclusive cost per repaired result;
- cases never correct with three plain or guided retries;
- shared vs model-specific mistakes; do not overinterpret a failure-selected sample as overall success rate.

## 3. Completion detection: shadow first, then test live

The 33-turn W2 data found 2 of 8 snapshots already correct; continuing those two cost 743.5s (22.3% of continuation time). This is an oracle-based upper bound, not a deployable detector.

In a separate long-task stream (Terminal-Bench subset, NetBSD or other reproducible tasks), run the cleaned worker protocol, both models where feasible. Preserve prior records for historical comparison but use matched runs to evaluate policy. A small initial set of 6-8 tasks plus known successful controls is adequate to expose new failure modes, not prove a general accuracy gain.

Collect checkpoints after observable artifact/state changes and at normal final-answer boundaries. Do not trigger solely on turn count. Freeze bounded checkpoint sampling (e.g. at most 3 per task, min 30s apart) and record why chosen. GLM sees the request, current artifacts, receipts, before/after evidence and may use limited read-only inspection. Ask for complete / incomplete / unsure, with evidence and missing requirements. In shadow mode never stop or alter the worker on that verdict. Offline, independently grade isolated snapshots with official tests and human checks; never expose tests to GLM or worker.

Measure false-complete decisions, correctly detected completion, time from first verified complete snapshot to actual termination, and estimated saved time minus review overhead. A task already correct but still running is distinct from a stuck task. A missing user-facing answer can still be required; report artifact correctness separately from complete response. Only if shadow evidence is promising, freeze a small prospective matched baseline-vs-GLM completion gate trial on new tasks. Do not auto-stop on an uncertain verdict.

## 4. Execution and handoff

- First land the cleaned protocol as an opt-in/new default for new non-frozen runs, with tests.
- Run GLM diagnosis across the frozen case set, then P/G in complete matched blocks. If compute is tight, prioritize P/G on both models over F or long-task stage.
- Start the long-task shadow experiment separately as resources permit. Keep its results and time accounting separate from short tasks.
- Record every command and frozen hash as required by Gym AGENTS.md; preserve raw receipts and GLM verdicts, rejected hints, case list, blind readings, costs and failures. Commit plan before measurements and incremental complete blocks. Keep all departures explicit.
- Compare with docs/glm-debug.md, docs/rules.md, docs/execution-protocol.md and docs/execution-protocol-2.md at 7d786a3 or newer.

**Hypothesis:** GLM can identify semantic errors the worker does not recognize; a targeted correction is more useful than another seed alone. Independently, completion detection may save more long-task time than arbitrary watchdogs. Neither hypothesis should be promoted to a default semantic recovery policy until measured on unseen cases.
