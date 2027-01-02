# Gym — semantic interpretations before execution (C/E → D/F)
2027-01-02 | Yoga GPU | handoff for Claude

## Goal

Test whether the small worker models can generate and evaluate explicit task interpretations **before any tool action**, and whether a different local model or several competing interpretations can prevent semantic collapse. Separate task interpretation (frontend) from execution (backend). C is a negative control; the interesting comparisons are E, D and F.

Do this on previously wrong tasks first. Do not redesign GLM's debugger, turn-count watchdog or recovery policy here; that will be a separate experiment after Ryzen finishes. No mandatory done/error tools. Follow docs/worker-protocol.md and AGENTS.md. Preserve existing runners, plans and evidence.

## 1. Cases and settings

Use the failures of the unreviewed A arm in the latest completed semantic-intervention battery (evidence/semantic-intervention; docs/semantic-intervention.md at 9824c04 or later). Blind labels: LFM3 43/60 correct, Bonsai 44/60 correct, hence 17 + 16 = **33 model/task failure cases**, 10 shared failures (23 distinct requests). Verify the count against sealed labels and run keys, not the strict automatic grade. Include all 33; do not cherry-pick. These are known failed executions, not a representative estimate of general task success. This is independent of the 42-case rules-battery recovery experiment on Ryzen.

If runtime is tight, freeze a deterministic complete first block with both models represented and shared failures included, then finish the rest. Do not give the worker or judges the previous failed trace, reference, grader output or knowledge that these cases were selected for failure. Use the request and the normal working-directory/tool context only. A model working as judge must not know the worker identity. Case labels and original failure reasons are private to evaluation.

Both LFM3 1.7B Q4_K_M and Bonsai 9B Q2_0, Yoga Vulkan, verify hashes, native chat templates and identical comparable worker settings (24,576 context, 300 s execution cap, seed 1, temperature 0.7, top-p 0.8, usual thought limit). No GLM in the primary run: reciprocal local model judging only. A fixed existing external reviewer as a reference may be tested separately later, not required now. Use one GPU model at a time; batch proposal generation, judge evaluations and execution by model to avoid loading weights per case. Record reload times separately.

## 2. Arms — C/E first, then D/F

| Arm | Interpretations | Judge |
|---|---|---|
| C | One | Same worker model, fresh judge context |
| E | One (same as C) | Other local model, fresh judge context |
| D | Up to three distinct candidates | Same worker model, fresh judge context |
| F | Same candidate set as D | Other local model, fresh judge context |

For LFM3 worker, use Bonsai as cross-judge; for Bonsai worker, use LFM3 as cross-judge. Roles are isolated context instances, not different personas in the same conversation. Self-judge uses exactly the same weights as worker. Neither judge sees previous sampling reasoning or previous execution. Include the same original first interpretation in the multi-candidate set so additional candidates—not a totally different initial draw—are the variable. Reuse the exact C/E candidate and D/F candidate set. The old A result is the historical baseline; a new unjudged execution of the single interpretation (B) is a useful inexpensive control if time permits, but not required before C/E/D/F. Without it, do not claim that judging itself beats interpretation-only prompting.

### Phase 1: generate one and judge it

From the original request/checkpoint, ask the worker to produce a short interpretation of the desired result, scope, selection, constraints and observable success condition. Do not produce a command, plan of commands, or solution. Use a small text or structured schema. Target <=64 generated content tokens per interpretation (exclude mechanical delimiters; record actual generation and thinking tokens). No filesystem or tools in this stage.

Freeze the single candidate. Both judges independently compare it to the original request and respond with:
- accept / reject / unsure;
- candidate ID;
- which clause(s) are unsupported, omitted, contradicted or unnecessarily narrowed;
- short corrective principle if rejected (<=64 content tokens, no command or exact solution).

If rejected, the original worker regenerates the interpretation once using the corrective principle, not a rewritten answer supplied by the judge. If accepted, use the candidate unchanged. If unsure, record it and ordinarily use the initial candidate. If the judge produces an invalid answer, timeouts, or cannot produce a valid interpretation, record separately and use a frozen baseline fallback (original request alone if no candidate; otherwise the initial candidate). No forced extra retries. If the new interpretation is still wrong, let downstream evaluation expose that. Do not re-review it or add more recovery stages in this experiment.

### Phase 2: generate additional interpretations, then judge

After the C/E executions are complete, extend the frozen original candidate with up to two genuinely distinct interpretations. Ask for alternatives that would lead to different actual behavior (scope, target, constraints, result); do not force artificial ambiguity or reward irrelevant alternatives. Generate candidate two and three together or with a fixed branching scheme; choose and freeze method before measurements. Same original request and candidate one, no visibility of C/E grades or feedback. If only one reading is reasonable, allow one candidate. Detect exact duplicates and record semantic paraphrases separately.

Present same candidate set to both judges in a fixed random order per task (same order for both, no worker identity). Ask for clause-level validation of each candidate and the best supported viable interpretation, or reject all / unsure. A candidate that contradicts an explicit requirement cannot win merely by sounding confident. Accept multiple genuinely equivalent readings, use deterministic tie-break by fixed candidate ID. If all rejected, provide one corrective principle and allow worker one revision from the original checkpoint as in C/E; if unsure use first candidate by recorded ID. Capture verdict for every candidate and selected ID. Same 64-token bound per interpretation and corrective principle. No new tool action yet.

### Execution for all arms

Discard the interpretation generation/judge conversation from worker execution history. Restart from the same original request and clean machine state, inject only the chosen or revised interpretation as a runtime note at a fixed position (original user request remains visible). Run normal worker with no extra reviewer, no forced done(), no experimental error(), no W2/token watchdog, and no further semantic rewinds. Use same worker execution seed and budget in every arm, count all preliminary generation/judging/revision tokens and seconds plus execution (record actual wall time and sequential service time). Candidate-only judgments must not leak exact commands, answers, hidden fixture content or reference solutions; audit notes. If a harmful/unrequested operation is proposed, the normal sandbox and safety constraints remain.

This experiment tests explicit semantic IR. It is not a measurement of an online GLM debugger or tool-call verification. Keep those as separate future experiments.

## 3. Metrics — measure stages, not just final pass

Freeze annotation instructions, prompts, candidate budgets, judge settings, seed schedule, task order and baseline mapping before measuring. Use model-/arm-blind grading of interpretation candidates against original request and accepted task interpretations (never give those labels to the runtime). Distinguish:
1. Candidate validity / coverage: did candidate one correctly represent the task? Did the set contain at least one acceptable interpretation? Were there truly distinct alternatives or paraphrases?
2. Judgment quality: reject invalid, accept valid, false positives/negatives, abstentions; choice accuracy conditional on an acceptable candidate being present. For each reject/revise case, measure whether revision fixed or spoiled the interpretation.
3. Execution: success with valid selected interpretation vs invalid one, failed original case recovered, whether command semantics match the selected intent, whether worker ignored a correct interpretation, strict grader and blind human reading of actual answers and artifacts.
4. Costs: generated/read tokens per stage, model load, prefill/decode, time and number of GPU transitions, inference seconds and elapsed seconds per recovered task. Report original failed execution cost separately; this is a prospective pre-execution policy, not another turn of that run.

Primary comparisons: E vs C (cross vs self, one candidate); F vs D (cross vs self, candidate set); D vs C and F vs E (benefit of alternatives with same judge type). If unjudged control B runs, compare C/E to B to isolate judge utility. Compare paired saves/spoils, exact paired sign tests and uncertainty, stratified by worker. Since tasks overlap across models, cluster pooled intervals by task. Only complete paired blocks used for paired comparisons; genuine timeouts/invalid outputs are failures, infrastructure faults listed separately. Never promote a small difference as established. Historical baseline failures make recovery rate conditional; evaluate fresh unselected tasks and successful controls in a later confirmation, before changing defaults.

## 4. Practical schedule

1. Implement minimal proposal and judge harness (no tool access in the semantic phase), test scripted accepts/rejects/unsure, malformed output, duplicate candidate sets, one revision cap and correct fresh-state execution.
2. Freeze case list, prompts, token limits and hashes. Generate single interpretations for both models; judge self/cross in batches. Execute C/E with independent fresh sandboxes.
3. Commit C/E raw evidence/paired preliminary results. Do **not** tune D/F prompts or change selection policy based on them; freeze D/F before C/E outcomes are inspected.
4. Generate alternative sets without seeing C/E outcomes, grade against the same two judge roles, execute D/F. Commit complete blocks.
5. Record results and failures in docs/ and evidence/; preserve proposals, judgments, rejected feedback, actual executed commands, blind labels, receipt references, scoring key and costs. Use existing Gym conventions and AGENTS.md benchmark recording requirements; run applicable tests. Document deviations and timing. Do not change GLM's existing debugger prompts or the Ryzen runs.

Up to 132 primary worker executions (33 x 4), plus short generation and judge passes and optional B. Reuse exactly identical execution inputs with provenance if they truly match; report both logical and physical runs. Do not reuse merely similar outputs. Use existing time budget, no promises about finish time.

## Background reading

- Richter & Papadakis, *Underspecification Does Not Imply Incoherence: The Risks of Semantic Collapse in Coding Models*, 2026: https://arxiv.org/abs/2607.01953
- Deng et al., *Rephrase and Respond*, 2023: https://arxiv.org/abs/2311.04205
- Kadavath et al., *Language Models (Mostly) Know What They Know*, 2022: https://arxiv.org/abs/2207.05221
- Yao et al., *Tree of Thoughts*, 2023: https://arxiv.org/abs/2305.10601

Hypothesis: C will have limited value; E can work if cross-model interpretation judgment is sufficiently complementary; D may break semantic collapse via explicit alternatives; F combines both. Measure all, including C, rather than assuming the ranking. If correct interpretations frequently exist but the worker still fails, investigation should shift to implementation rather than semantic analysis. Treat this as a first explicit IR pass for Sage/GymVM, not a full JIT yet.
