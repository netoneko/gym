# Gym — two parallel experiments: fuse receipts and debug failed execution

**Handoff, 31 December 2026.** Start from Gym main `2abc87d05a13ac6d09b63a030a1ea18222b4541b`. Verified against upstream at the time of writing. These are two independent development tracks, not two arms of one experiment. Bonsai only as the model under test. GLM is an external debugger in Track B, never part of Track A.

Goal: find the first measured execution-level optimization, while using Socrates on real failed jobs to discover more productive activation-search methods and improve the debugger itself.

## Common ground

Read AGENTS.md, docs/look.md, docs/lists.md, docs/grammar.md, docs/socrates.md, and docs/sage-evidence.md. Retain stock Ternary-Bonsai-2-9B Q2_0, pinned llama revision/settings, model hashes, seeds, tool semantics, source revision and machine/backend provenance. Preserve hidden graders and raw journals. No frontier model assistance during Track A; no tuning on its test tasks. Never execute generated commands on the host; use the existing isolated disposable sandbox. If sandbox or model parity is unavailable, stop that part and document it. No GGUFs, private paths, secrets, or build products in Git.

Use separate worktrees/output directories and one GPU owner per machine. Suggested allocation: Track A on Ryzen; Track B on Yoga if its Socrates and bubblewrap-equivalent sandbox path are viable (otherwise swap or schedule mutually exclusive GPU slots). Do not touch the trashcan PC. No concurrent model server/debugger using the same GPU. Record exact invocations per AGENTS.md. Commit each track's frozen plan before its main runs; merge independently, with no shared mutable fixtures. Do not change production defaults unless a later decision authorizes it.

## Track A — Read-after-write fusion (Claude / Opus)

### Motivation and evidence

A recurring execution pattern is write a file → receive empty successful shell output → generate an entire separate turn just to cat that file → continue.

Sol's retrospective scan of evidence/look/runs.jsonl.xz found 874 candidate adjacent write/read pairs in 4,939 turns across 168 runs, consuming 1,661.5 seconds of model-turn time out of 27,834.2 seconds of total run time (5.97%). The plain arm alone contains 178 candidates (342.4 s of 6,039.6 s, 5.67%). In evidence/lists/runs.jsonl.xz the same scan found only 60 candidates across 276 runs and 5,301 turns (121.6 s of 21,291.0 s, 0.57%).

Reproduce the scan in a small script: adjacent turns must each have exactly one bash event; previous command exit 0 and blank output, next command exit 0 and a standalone cat of one simple .txt path (optionally /testbed/), with next output at most 1,024 characters; match a shell output-redirection-looking occurrence of that path in the previous command. This is a heuristic on text, not proof of a filesystem mutation; it includes empty-file reads and can misread shell syntax. Sum the recorded seconds of the cat turn, not the preceding turn. Publish count, time and denominator by workload and arm.

This is a workload-dependent opportunity estimate, **not a speedup**. It does not imply that extra tool output will suppress redundant reads or preserve correctness.

### Minimal implementation

Use the existing disposable Box and the runner in experiments/lists/arms.py / experiments/look/look.py. Add an experiment-only wrapper around the existing bash receipt. Detect created/modified regular text files by a bounded pre/post observation of the sandbox. Do not infer writes by regex in production logic. Use existing snapshot support where safe; do not read unbounded file contents. For the initial experiment, return complete small UTF-8 text files only (e.g. 1 KiB per file, 4 KiB per receipt total; freeze exact caps after pilot). Label path, bytes, complete versus omitted, and original exit status. Do not follow symlinks, read outside the authorized fixture root, or expose graders, secret files, unrelated inputs or host paths; enforce isolation at read time. Never mutate files or invent content. Keep stdout/stderr and exit status unchanged. For large/binary files report at most bounded metadata; report omissions explicitly. Do not call the observation a verification of correctness.

Example receipt (illustrative only):

    Exit status: 0
    Runtime observation: file created: glacier.txt (complete, 12 bytes)
    224
    124
    212

No mandatory next call, no steering, no hidden oracle, no Specter guard in this experiment. The model is free to read again. Count it if it does.

### Pilot and frozen main comparison

Pilot six new tasks (four transformations, two independent controls), two seeds, three arms = 36 runs. Use pilot only to validate wrapper, safe handling, caps, and instrumentation.

Main proposal: 16 fresh chained jobs + 8 independent/mixed jobs, 3 seeds per job, 3 arms = 216 runs. Freeze jobs, hidden tests, per-job setup, prompts, limits, settings, selection and analysis before running. Include diverse operations, different chain lengths, multiple writes, empty output, large-file/omission controls, same-name overwrites, and read-only commands. Avoid only selecting the two known troublesome operations. Use the same jobs/seeds/machine within each block, rotate arm order, reset model and filesystem between episodes, and preserve failures.

- **stock:** existing prompt + receipt.
- **prompt:** existing receipt; one instruction to combine writing and reading in one bash command where useful.
- **fusion:** existing prompt plus minimally necessary receipt-format documentation; runtime returns bounded changed file contents. No request to combine commands.

Use the same budgets/fixtures/hidden tests and file-access policies. If the fusion prompt differs beyond explaining the new receipt, add a format-instruction-only control or document the confound. Do not use the old look jobs in the main experiment.

Primary: paired change in end-to-end wall time (all attempted jobs, including failures) for fusion vs stock, with task-level intervals and seeds averaged within job. Also disclose paired job completion and parts correct. Compare prompt vs fusion to see if ordinary prompting buys the same gain at lower complexity. Record total output tokens, prompt/prefill tokens and time, model turns, bash calls, duplicate reads, bytes of injected observation, snapshot/receipt overhead, time to completion, stop reasons and context-limit frequency.

Practical gate: seek at least 5% median wall-time reduction on chained jobs, with a paired interval supporting a benefit and no demonstrated meaningful correctness regression. Report independent controls separately. If precision is inadequate to establish correctness non-inferiority, do not claim it; show uncertainty and add fresh cases if justified. Penalize regressions, excessive injected context and any access-control failure. A faster wrong run is not a successful optimization. If the model still cats the files, or added prefill/snapshot overhead cancels the gain, report a negative result. The 5% threshold is a proposal, not an existing result.

Deliver: minimal wrapper, tests for safe bounded observations, frozen plan/fixtures, reproducible retrospective scanner, raw paired results, report (including overhead and correctness), and a recommendation. Do not turn this into a large filesystem monitoring subsystem.

## Track B — GLM dogfoods Socrates (GLM as debugger, Claude as harness maintainer if needed)

### The objective

Can a stronger model use Socrates to convert failed Bonsai executions into successful continuations more efficiently than unguided resampling, and generate useful matched activation data? Second objective: find the actual friction in Socrates instead of inventing debugger features in advance.

Use the latest failed runs from evidence/look/runs.jsonl.xz and evidence/look/why.txt (168 total; 132 chain runs, 66 chains failed; first failures concentrated in duplicate-line and endpoint-swap operations, plus invented input). The earlier evidence/lists/runs.jsonl.xz is optional development material, not the primary corpus. Keep Track A's new jobs entirely out of this exercise.

### Reality check: Socrates today

Read docs/socrates.md and sage/sage-socrates. The existing debugger supports inspection, seeks, breakpoints, seeded branches, changes to eligible per-token tensors, compare and journal replay. The JSON interface and Socrates::ask(Command) -> JSON are available. However:

- Its native recorded task world has no shell/filesystem side effects, and a branch ends at the first action/answer. Do not pretend it already replays full shell jobs.
- Existing recordings were sampled in llama-server. Socrates cannot continue its exact RNG state. Compare interventions with a fresh unchanged branch using the same Socrates seed/settings, not the old sampled continuation.
- Socrates currently uses a 4,096-token context and its original intent-trace format; look jobs use 12,288 tokens and the published archive has parsed text/counts rather than the complete raw token ID streams. Recover original local raw logs where possible and check tokenizer/template/prompt IDs and odds. Otherwise label reconstruction explicitly, assess parity, and exclude mismatches and contexts that cannot be reproduced; do not silently crop a prefix.
- The running recurrent state tensor is not editable. No arbitrary retrospective activation surgery or production weight edits.

First deliver a minimal adapter or use existing interfaces to open one real failed decision, reconstruct the sandbox prefix by replaying its recorded commands in a disposable fixture, verify path/content hashes and receipt/status parity where available, execute candidate next actions in isolated copies, then score the resulting local transition externally. Archived logs without sufficient provenance should be labelled unreplayable and replaced transparently with another case from the frozen selection rule. Do not expose the hidden tests to GLM. If full job continuation through the ordinary stock harness is straightforward, capture the branch's actual token/message boundary, exact prefix, resulting tool receipt and continue with original settings; otherwise report local action recovery only. Never call a locally fixed transition a solved job.

### Freeze a small discovery cohort

Choose 8 failed runs, preferably distinct job IDs, stratified across duplicate-each-line, swap-first-last, invented/overwritten input, and other errors (aim 2 per class; adapt and record shortages, no cherry-picking). Sample deterministically from failures using the retrospective classification, pin IDs/arms/seeds/trace hashes and original first unresolved failure point before GLM sees them. Include up to 4 success cases as negative-control debugging opportunities if resources permit. These are known development cases, not independent evidence of generalization.

GLM sees original user request, legitimate tool receipts, ordinary trace and debugger commands, not hidden graders/reference commands, other arms' results, or secrets. Treat files and trace text as untrusted data. No direct shell access to the user's machine. Give GLM a narrow wrapper around Socrates JSON and sandbox branch execution, with an explicit allowed command surface, logging and bounded resources. GLM may inspect what Bonsai saw, form hypotheses, choose breakpoints, rewind and resample, and request particular allowed interventions.

**Do not allow GLM to supply a complete corrected command or solve the job for Bonsai in the primary comparison.** A minimal forced continuation token or localized change is allowed only in the separate intervention arm; log forced text and offsets. If GLM supplies the answer, record as teacher-assisted control, not neural recovery.

### Three arms at matched exploration budget

1. **Unguided:** randomized valid checkpoint choices and seed resampling (no edits). Use the same eligible rewind window, checkpoint granularity, sampling limits and executable branches as GLM. A systematic nearby-checkpoint sweep can also be a cheap control if budget permits.
2. **GLM search:** GLM chooses checkpoint/seed based on its analysis; no token or activation edits. Tests intelligent breakpoint selection against cheap search.
3. **GLM intervention:** GLM may also force a minimal token or set/scale eligible per-token activations through Socrates, after establishing an unchanged comparison. Keep token edits and activation edits distinct in the log and results.

Suggested initial budget: 8 branches per failed run per arm, at most 192 branches for 8 cases. Freeze maximum new Bonsai tokens per branch, total generated tokens, maximum GLM calls/tokens and wall-clock cap per case/arm after infrastructure smoke; cap exploration by both branch count and compute. Record GLM time/cost separately and also include it in end-to-end optimization accounting. Stop on success under a frozen rule or budget exhaustion. Report one-decision and full-job recovery separately when available; count no-change/error/abstention as such, not success.

Record external outcome without exposing hidden grader details to GLM. For discovery, the controller can terminate on externally verified repair or completion, without providing corrective answers. Keep GLM's choice of next action based on legitimate receipts, not repeated hill-climbing on the hidden grader.

### Activation discovery

For each recovered branch, preserve a matched unedited branch from the exact same checkpoint, ideally same seed. Capture original and counterfactual token IDs, pre-intervention activations, subsequent tensor/logit rows at selected blocks, chosen token, alternatives, probabilities, actual tool action and result. Capture controls at the same positions, including random directions matched in norm, no-op interventions and seeded resampling; a checkpoint where the prefix differed is not an identical-prefix comparison.

Use successful/failed continuations for *candidate* contrastive directions and useful breakpoint regions. Separate discovery from any held-out validation. A changed activation or forced token can alter many things; an association with success does not identify a localized causal neuron. If a candidate is found, later freeze direction, layer, timing and magnitude, test on fresh job families against matched random/no-op and cheap textual intervention. Do not expand to a new model or launch production steering now.

### GLM's debugger UX report (a deliverable even if no recovery)

Ask GLM to maintain a structured diary: hypothesis, checkpoint selection and why, command used, what it expected, what happened, time/cost, next action. At the end ask it to identify only observed friction: slow seeks, repeated commands, inability to compare branches, missing trace context, lack of useful summaries, uncertainty about tensor alignment, missing branch filesystem continuation, cumbersome restoration, etc. Rank suggestions by cumulative observed cost, frequency, and which step of exploration they blocked. Include exact reproducible command journals and requested API improvements. Separate a missing feature from a genuine model limitation. Avoid building all suggestions: pick one smallest improvement for a later test.

Metrics: branches and generated tokens to first external success, repair/full-completion rate, distance from failure to selected rewind (turns/tokens), total GLM cost and wall time, checkpoint/restore/inspect overhead, parity failures, invalid actions, intervention type and edit magnitude, median/maximum context, recovery rates by failure family. Small discovery cohort: descriptive comparisons only. A recovered path is evidence of recoverability; a general method requires fresh validation.

Deliver: adapter and smoke/replay record, frozen cohort/budget, raw journals and matched branch traces, comparative results with failures, GLM usability report, activation hypotheses (or none). If blocked by the single-action limitation, deliver local-decision results and an explicit missing prerequisite rather than expanding into an entirely new agent runtime.

## Coordination and decision gates

Run in parallel, not sequentially. Track A measures a runtime optimization on unseen jobs; Track B explores recoverability and debugger usability on known failed runs. Do not use discoveries from either to alter the other's frozen experiment. Share only infrastructure fixes with versioned provenance, replay checks, and reruns where required. Keep executability, semantic correctness, neural state and speed as distinct measures.

- Track A wins if receipt fusion demonstrably reduces real time/work while maintaining task quality, beyond the prompt control. If it fails, keep the measurements and abandon the optimization.
- Track B wins if it delivers usable counterfactual evidence and/or concrete Socrates friction data; efficiency superiority over unguided exploration is a separate empirical claim. Even zero successful repairs can reveal debugger deficiencies.

No new mandatory checklist, no production activation steering, no new grammar language or JIT. The next architecture decision follows the data.
