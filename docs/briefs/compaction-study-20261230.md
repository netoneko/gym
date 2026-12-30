# Gym: small-context compaction study on Ryzen

**Commissioned by Kirill, 30 December 2026. Research brief for the agent running the study.**

## Objective

Determine whether an unchanged Ternary-Bonsai-2-9B can sustain useful, coherent work across repeated context compactions, and which memory policy yields the best verified work per second on Ryzen. Study the meaning that survives compression, not merely the number of tokens saved. Use **both Oof and the Microsoft CompactionBench workload**: Oof for controlled diagnosis; CompactionBench for long-running, cumulative coding tasks.

Do not implement a new inference engine, change model weights, or introduce external model assistance into the actor. Sage integration is future work, contingent on these measurements. Use the Ryzen machine's existing Gym/llama.cpp installation and record its actual CPU/GPU/backend instead of assuming that its performance matches the Yoga.

## 1. Motivation and established evidence

Read Gym's `AGENTS.md`, `docs/errands-collected.md`, `docs/runs/20261230-errands-collect.md`, `docs/task-memory.md`, `docs/context-budget.md`, `docs/sage-v0.md`, and `agents/oofs.md` first. Pin the current commit and distinguish new results from development data.

The frozen 30 December run used Bonsai Q2_0 (q2p; documented SHA256 1f884aa56aacd2bbbb2e4b7abaead2b1102b74a9c75a23fc33dab916813a384d), 12,288 context, compaction at 9,000, temperature 0.7, top-p 0.8, top-k 20, min-p 0, thinking budget 256. The server hash and revision could not be directly verified in that run; verify them here.

- 54 errands: 22 correct, 13 partly correct, 4 wrong, 15 no answer. Local strict success 18/25; web strict success 4/29. All no-answer runs were web tasks.
- 842/1,605 logged calls produced no new nonblank lines. This is not equivalent to no progress: all four inventory attempts succeeded despite 55/93 calls producing no new lines.
- 57 compactions across 35 runs; 53 have useful adjacent tool observations. New lines before/after 30/53 and 34/53; no convincing evidence that compaction independently cures stagnation.
- Independent parsing of all 54 published JSONL traces: 56 compactions have adjacent model turns with prompt-token counts. Median prior prompt 8,952.5 tokens, following prompt 1,339.5; median summary 220 tokens. Compaction requests took 2,707 seconds in aggregate, median 49.0 seconds, around 18% of the recorded collection wall time. Maximum three natural compactions in an attempt.
- In r03-pigeon-a01, compaction turned an incorrect interpretation of RFC 1123 into confident purported knowledge. Loss of epistemic status is a distinct failure from forgetting.
- The task-state ledger improved 33/48 to 38/48 in the first sealed seed, with a wide interval; the improvement was concentrated in one progress template. This is a promising mechanism, not a general performance claim.

There are three separate problems: execution (obtain facts), progress (choose useful actions), and memory (retain or recover what was obtained). Do not conflate them or claim that a compression policy fixed an execution failure without verifying the causal difference.

## 2. Research basis

1. Satish et al., [Beyond Token Savings: A Systematic Study of Context Compression in LLM Agents](https://arxiv.org/abs/2609.32961), 2026. Nearly 35,000 agent runs. On Qwen, SWE-bench compression can preserve success and reduce latency, while Terminal-Bench policies using roughly a third of the tokens can take 20–80% longer. The proposed explanation is that source trees and patches can reconstruct working context, whereas terminal workflows may depend more on earlier observations. Policy rankings vary across models. Preserving recent history and discarding tool outputs before structured rewriting helped across the tested SWE-bench models. This is the hypothesis to test on Bonsai, not a guarantee.
2. Liu et al., [Benchmarking Long-Horizon Agent Context Compaction with CompactionBench](https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf), 2026. Based on 13.5M Copilot sessions; production compaction removed a median ~73% of prompt tokens and median cache hit rate fell from 99% to 27%. The benchmark evolves repositories over sequential requirements; APEC prepares indexed segment summaries progressively and asynchronously, retaining a reusable prefix. Reported improvements on frontier models do not automatically transfer to Ryzen or Bonsai.
3. Lindenbauer et al., [The Complexity Trap](https://arxiv.org/abs/2508.21433), 2025. Simple observation masking can rival LLM summaries in coding tasks.
4. Kang et al., [ACON](https://arxiv.org/abs/2510.00615), 2025. Optimize compression guidelines using failure comparisons; smaller distilled compressors are viable.
5. Sun et al., [Scaling Long-Horizon LLM Agent via Context-Folding](https://arxiv.org/abs/2510.11967), 2025. Trained agents with subtask folding can operate with substantially smaller active context; not evidence for untrained folding in Bonsai.
6. Zhang et al., [Recursive Language Models](https://arxiv.org/abs/2512.24601), 2025. Treat long context as external accessible data.

## 3. Workload A: Oof — controlled review

Reuse `experiments/oofbox/` and the original review of `oof-rs-nostd` revision d8a371e. Read its answer key only on the evaluator side, never in model context. Use the existing read/prove task variants, or clearly label any newly authored variant. Run the known solutions and all `try.sh` reproductions first under the same user, filesystem, tool and execution limits as the agent.

This is the bridge between SWE-bench and Terminal-Bench. The source tree is persistent, but discoveries from testing are transient unless externalized. The original task has reproducible defects, concrete false positives (e.g. missing newline is intentional given the command-substitution caller), and faults requiring actual execution to establish. Preserve the original review scoring, including false claims; additionally score evidence and memory.

Probe whether the model:
- remembers a defect already established, including reproduction details;
- preserves relevant constraints, e.g. an intentionally absent newline;
- avoids resurrecting a disproved hypothesis;
- distinguishes an observed defect from a suspicion;
- still knows what remains to be reviewed.

Do not give the actor the expected defect list, oracle state, or hints derived from the hidden answer key. Test retention at matched checkpoints using copies of the model state/log. Do not add probe answers to the live trajectory. Never call a forgotten fact a failure if it was never correctly established before compression.

## 4. Workload B: CompactionBench — cumulative software evolution

Use **Microsoft's Liu et al. CompactionBench**, not an unrelated repository with the same name. Locate the official release/artifacts; no official runnable release was independently verified when drafting this brief. Record provenance, revision and license. If no official runnable harness exists, reconstruct the selected workload from its paper and SWE-EVO sources and label it explicitly as a CompactionBench-derived implementation, not a reproduction of the official scores.

The published study uses eight release transitions with 315 changelog requirements:
- Conan 2.0.2→2.0.3 (22) and 2.0.14→2.0.15 (43)
- Dask 2022.9.2→2022.10.0 (25), 2023.3.2→2023.4.0 (39), 2023.6.0→2023.6.1 (21)
- DVC 1.0.0a1→1.0.0a2 (34), 2.8.1→2.8.2 (30)
- Pydantic 2.6.0b1→2.6.0 (101)

Start with a feasibility pilot on one short transition (Dask 2023.6.0→2023.6.1 or Conan 2.0.2→2.0.3; choose based on reproducible offline dependencies and a viable reference solution). Retain the same working tree and session across successive user requirements. Begin at the specified base revision. Requirements are introduced incrementally in documented order, not all in the initial prompt. Keep the project's actual executable tests, and use a trusted independent grader after each requirement and after the full transition.

Prevent shortcuts: remove target release refs, future commit history, hidden tests/answers and network access to target implementations; pre-stage required dependencies. Do not grade agent edits to the test oracle. Record tests already failing at base. Avoid treating missing dependencies or impossible time caps as model failures.

If Bonsai cannot solve a meaningful number of individual requirements even with generous context, this workload would measure raw coding capability rather than compaction. In that case preserve the result, run independent per-requirement feasibility controls and select a manageable prefix of the official requirement stream (label it a subset). Expand only if useful. Do not silently replace this benchmark with synthetic tasks.

Require natural repeated compactions, ideally at least four and eventually eight in a session, with newly introduced requirements and genuine tool outputs between boundaries. Track old-requirement regressions as later work proceeds. Number of compactions is an outcome, not a target to force by adding meaningless padding. Compare at matched delivered requirements, not only completed sessions.

## 5. Experiment matrix

Keep model, tool API, prompts, sampling, per-call output/think budgets, task snapshots and execution budget matched. No catch/steering/task-manager tweaks in the primary comparison unless identical across all policies. Capture the complete configuration and hashes. Use independent seeded attempts with order balanced or randomized. Separate development tuning from final evaluation.

Policies:
- **FC:** uncompressed reference, large enough to complete where hardware permits. If not feasible, report this rather than secretly truncating.
- **S:** current synchronous whole-history summarization; reproduce existing Gym behavior exactly before tuning it.
- **M:** deterministic old-tool-output masking, preserving recent raw turns and actions. Retain an event ID, exit status and output reference; no invented summary. If this cannot bound the context, report that limitation, and define a deterministic bounded eviction fallback as a distinct policy.
- **L:** persistent structured ledger of goals, findings, observed evidence, disproved hypotheses, pending work and recent raw turns. Actor may propose entries; runtime must preserve provenance and distinguish claims from observations. No oracle assistance. Count extra model calls, tokens and time.
- **P:** progressive segment summaries, retaining earlier summary bytes until a defined rollover. Synchronous initially, so summary policy is isolated from concurrency.
- **PA (optional follow-up):** P with asynchronous preparation in the style of APEC. Measure separately. On a shared Ryzen inference engine, overlap may contend for bandwidth and compute; no assumption of free parallelism.
- **R (negative diagnostic):** reset to original request plus necessary system/tool setup, preserving the same versioned filesystem. Distinguish this from resetting actual world state. Use primarily in checkpoint replay.

Candidate active context sizes: 2,048, 4,096, 8,192 and 12,288 tokens, with a larger reference when viable. First account for system prompt, tools, output reservation and summary budget. Declare infeasible cells (especially 2K) if they cannot fit; never silently alter tools to make them fit. Thresholds should leave headroom for completion and tool results. Use the existing 9K/12K condition as the initial anchor; preregister proportional thresholds for other capacities. Apply the same token-budget accounting to the ledger and progressive summaries.

**Staging to avoid wasting Ryzen time:**
1. Smoke test Oof and one CompactionBench transition. Verify reference solutions, token limits, session continuation, logs and graders. Time a whole episode before scheduling.
2. Oof screening at 4K and 12K: S, M, L, P and FC when feasible; three seeds per cell, then extend to 2K/8K and additional seeds if discrimination warrants it.
3. CompactionBench pilot: FC (if possible) and S at 4K/8K. If capable, compare M, L and P at the same context sizes; use three seeds initially. Expand to another transition or additional trials only after inspecting initial results. Avoid a full Cartesian sweep on a single machine before runtime is known.
4. Optionally PA on the most informative case once P is correct and measured.

These are proposed pilot settings, not a fixed compute allocation. Report elapsed time and remaining budget after each useful stage. Do not launch an unbounded unattended sweep.

## 6. Independent semantic stress test

Use the existing 57 summary checkpoints from the errands collection as development data and create new held-out cases from Oof/CompactionBench. Use 0, 1, 2, 4 and 8 compactions, testing both:
- repeated compression of the same information (isolates semantic degradation);
- compression with matched new observations between boundaries (tests a realistic evolving working set).

Measure facts, semantic relationships, negative knowledge, procedure, task status, constraints, temporal supersession and epistemic status. Plant counterfactual identifiers or task-relevant facts if useful, but retain natural findings as the primary probes. Keep probes independent from the actor and check them at zero compactions to establish that the information was actually usable. Use a common frozen event stream in the offline operator comparison; use real agent rollouts to measure downstream behavior. The two tests answer different questions.

Track: correct retention, omission, distortion, fabrication, obsolete-state resurrection, and recovery using external evidence. Treat direct recall without tools and successful retrieval with tools as separate measures. Multiple checkpoints from a run are correlated. Do not count them as independent tasks.

A useful illustrative model is R(n)=p^n if per-boundary retention is constant and independent. It is not a prediction of Bonsai: information can be selectively lost, recovered or corrupted. Fit actual curves and report uncertainty instead of assuming exponential decay.

## 7. Measurements and analysis

Primary outcome: independently verified successful deliverables/requirements for a fixed budget, and verified work per wall-clock hour. Report task success and time separately, including unsuccessful/capped runs; do not optimize token savings in isolation.

Additional:
- cumulative tests passed and previously satisfied requirements regressed;
- Oof distinct verified findings, false positives, recall of established discoveries and revival of disproven hypotheses;
- requests, tool invocations, repeated commands, progress events, premature stops and honest blockers;
- peak live context, total prompt tokens, fresh prefill tokens, cache-hit tokens, decoded tokens;
- compaction count, summary lengths, compaction prefill/decode latency, foreground delay, cache rebuilding and wall time after a boundary;
- actual memory/RSS/VRAM, throughput, power or energy only if measured;
- cost of any external retrieval, state update, replay or asynchronous summary.

Record per-call events with before/after context state, exact token counts, model/server identity, status, timing and state/ledger version. Bonsai uses mixed full-attention and Gated DeltaNet layers: cache manipulation must preserve consistent recurrent as well as KV state. No unsupported claim that arbitrary cache splicing is valid. For async runs, compare measured foreground throughput, contention and total resource use.

Report paired results for identical cases, grouped by independent task/transition rather than treating repeated tool calls as samples. For very small task counts, present individual runs and uncertainty instead of broad statistical claims. If possible bootstrap over task groups with sufficient groups; if not, label results exploratory. Predeclare primary comparison and inspect raw trajectories before attributing cause. Keep all failed runs, distinguish infrastructure errors, and audit IPs/visitor tokens before publishing.

## 8. Deliverables and decision gate

- A reproducible study directory and frozen manifest in Gym, plus separate raw/published evidence.
- Short report with results for Oof, CompactionBench, and checkpoint retention separately, including resource breakdown, per-boundary plots and specific failure examples.
- Show policy × context-size tables, curves of retention versus compaction count, verified work and regressions versus cumulative tokens/time, and cache-hit changes at compaction.
- Explain where results agree/disagree with Beyond Token Savings and APEC, with model/task/scale limitations.
- Provide a recommendation for Sage, not an implementation: deterministic eviction, explicit task state, progressive summaries, external recovery or some combination. Do not combine arms until standalone results have been reviewed.

The deeper runtime hypothesis: the prompt is bounded working memory; the lossless execution log is backing storage; the task ledger is explicit process state; completed subtasks can be reclaimed. The system should not have to remember its entire execution trajectory to continue a task correctly. A reliable 4K–8K active context over hundreds of thousands of cumulative tokens would be more interesting than simply stretching context size.

**Stop after the staged study and present findings to Kirill before further architecture work.**
