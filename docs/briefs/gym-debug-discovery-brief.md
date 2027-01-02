# Gym — independent GLM / Sol debugging discovery
2027-01-02 | Ryzen | handoff for Claude

## Objective

Explore how two capable supervisors, GLM and Sol, debug failed or stalled executions of the small workers, rather than benchmark another fixed recovery policy. Let them develop and try different debugging strategies independently. The deliverable is **a library of replayable debugging interventions and candidate strategies** that we can evaluate on cheap local replays later. Successful live recovery is valuable evidence, but not the only objective.

Keep the Yoga C/E/D/F interpretation experiment untouched. Follow docs/worker-protocol.md for new worker runs: ordinary tool-free final answers, no done/error requirement, no turn-count watchdog. Read AGENTS.md and latest main; existing frozen runs, graders and evidence remain unchanged.

## 1. Pick a small set of useful failures

Start from committed receipts and fixtures; no expensive new search for failures. Choose and record the case IDs before either supervisor sees them. Use the latest completed evidence:
- 4 short failure cases across both LFM3 and Bonsai, representing wrong scope/interpretation and wrong method, preferably including at least one shared task with both workers. The recent rules/semantic intervention failures and GLM-recovery cases are useful development material (e.g. nl-783 path preservation, nl-7721 scope/rename, nl-646 extension constraint). Do not give the supervisors the prior GLM diagnoses, graders or answer labels.
- 2–3 longer failed or stalled runs with preserved receipts and reproducible environment, from Icarus/NetBSD or Terminal-Bench (e.g. a task with a near-complete result and a task with many repeated attempts). Prefer cases where we can reconstruct state without spending much GPU time. Include an already-correct-but-unfinished checkpoint if available as a completion detection challenge.
- A couple of successful control traces interleaved, unlabeled, if cheap; the supervisor should be free to say no fault exists.

These are development cases for discovery, not held-out validation. Record model and task selection provenance. If the task snapshot cannot be reconstructed, choose the next prespecified case and log why.

## 2. Run two isolated supervisors in parallel

GLM: use the already configured GLM model/API on Ryzen, record exact ID/settings. Sol: use the actual configured Sol model/endpoint or CLI available to the user, record exact ID/settings. Do not substitute another model if unavailable; report that and preserve the GLM work. Never expose credentials in prompts, files or logs.

Start GLM and Sol independently on the **same case set**, without seeing one another's diagnoses, strategy choices, or results. Use their normal agent interfaces where possible with the existing Socrates tools. Parallelize network-side reading, hypothesis generation and independent inspection. Local GPU worker inference must not contend (unless a separate device is explicitly allocated): queue worker reruns, interleave by supervisor and case, preserve isolated context and world copies. Account for queue/wait and model reload time separately. No shared mutable fixture or journal between tracks.

Each sees original request, recorded worker calls/results, available before/after files and a candidate answer if any. It may ask bounded diagnostic questions and inspect isolated disposable state copies. No gold solution, hidden tests, grades or answer label. A read-only inspection may use the existing diagnostic tool restricted to sandbox copies, not the live host. Use the same information and tool affordances in both tracks.

### Common assignment (do not prescribe a single debugging algorithm yet)

> Debug this small-model execution. Determine what the requested result is; establish what the worker actually accomplished. Identify plausible root causes and gather enough evidence to distinguish them. Decide which intervention, if any, is most likely to help, and try it using the available checkpoint/replay tools. You may inspect alternative checkpoints, request a different interpretation, propose a narrow corrective hint, continue from current state, or stop if evidence says the task is complete. Preserve your hypotheses, observations, selected action and reason, and a reproducible definition of the strategy. Do not assume every run is wrong; do not silently solve the task yourself. Separate a diagnosis from a proposed repair and from evidence that the repair worked. If you give the worker a concrete solution rather than guidance, label that as assisted solving, not autonomous recovery.

The assignment sets boundaries but leaves the choice of workflow free. We specifically want to discover how GLM and Sol differ: whether they form an independent interpretation, compare requirements, inspect files, identify the earliest causal turn vs symptom, distinguish a capability gap from a misconception, and decide when to rewind, continue, or stop. Neither gets the other supervisor's prompt/output beyond the shared assignment.

## 3. Budget and intervention execution

Suggested initial budget: 90–120 minutes total wall time on Ryzen, adjust to availability. Start with short cases for quick iteration, then longer cases. Work in complete paired blocks, but if a branch is clearly futile, record it rather than repeatedly burning GPU budget.

Per case and supervisor: up to 2–3 live worker repair attempts, each with a fixed 150 s budget for short tasks or a prespecified larger cap for long tasks. Cap reviewer token/time budget and inspection tool calls (suggest 120 s/4,096 output tokens/8 looks initially for short cases; larger only as explicitly recorded for long cases). Supervisors may propose more **unexecuted** candidate interventions cheaply; mark them untested. Freeze limits before running, but permit exploratory departures only with explicit provenance and costs. Prefer one clean probe per hypothesis to repeatedly running entire long tasks.

Use exact original worker quantization/template/settings and isolated state. When a supervisor wants to rewind, reconstruct the appropriate old context and machine state in a fresh disposable copy, verify replayed observations, and record divergences. When continuing live-style from a faulty end state, do not silently undo changes or repeat irreversible actions. Distinguish context rewind, snapshot restore and new conversation. Assign unique turn/receipt IDs. Preserve every proposed correction unchanged, including ineffective ones.

Do not reveal hidden grader output to supervisors during discovery. The evaluator may inspect official results in separate disposable copies after an intervention to score it; record outcome separately. A result that happens to pass after intervention is not proof the suggested root cause was correct. Keep hint leakage explicit: a generic correction, a concrete algorithm hint, or full answer supplied are different intervention classes. Do not compare these as if equal autonomy.

## 4. What to collect for future cheap replays

For each case/supervisor:
- original task, worker model/settings, initial machine snapshot or reproducible replay prefix, receipt IDs and original final state hash;
- independently stated requirements and actual outcome; uncertainty;
- candidate diagnoses, evidence sought, observations that support/falsify them;
- **symptom turn**, **hypothesized originating turn**, and actual checkpoint;
- each proposed intervention: exact text, intended scope, input message role/position, seed, budget, state policy, suggested verification and whether executed;
- actual tool calls, environment changes, evaluator result, timing, worker/reviewer tokens and external cost;
- failed branches, stopped attempts, instances where no fault was found;
- leakage flag and whether the supervisor supplied commands or solved the task itself.

Use a small structured record plus full receipts. Store strategy IDs and tag, for example, interpret-first, constraint-diff, inspect-state, causal-bisect, targeted hint, neutral rewind, alternate checkpoint, forward repair, alternate model, verify-completion. Allow new categories rather than forcing them into these examples.

At the end, compare the two tracks side by side. Note where independent diagnoses agree/diverge, which inspection changed the hypothesis, which new interventions appear useful, and what could be deterministic or handled by the local worker. A compact strategy card should include:

    strategy ID
    trigger condition
    necessary inputs
    decision procedure
    exact replay recipe / hint placement
    verification criterion
    expected cost
    known failure modes
    cases/evidence (including counterexamples)

Make each card implementable in Socrates, without requiring a general autonomous debugger.

## 5. Later: freeze and evaluate, not now

After discovery, select promising strategies by explicit criteria (e.g. ability to identify a fault before expensive execution, evidence rather than plausible narrative, low replay expense, success without solution leakage). Freeze them before testing on distinct held-out failed traces and successful controls. Use shared snapshots and matched seeds, existing neutral-note replay baseline, old GLM debugger baseline where relevant, and identical budgets. Separate diagnostic correctness, causal localization, repair effectiveness, and completion verification. Evaluate at case level with repeats clustered, charge all cost. Do not estimate population success from these selected failures or promote exploratory successes to defaults.

## 6. Outputs and stopping condition

Follow repo AGENTS.md. Suggested paths docs/plan-debug-discovery.md, docs/debug-discovery.md, experiments/debug-discovery/, evidence/debug-discovery/; preserve actual inputs, outputs, receipts and scripts. Record invocations/settings and commit incremental paired cases as they complete. No broad runtime rewrite during this session. The important output is a comparison of **different debugging procedures**, not just a win/loss leaderboard.

Stop when time is up or when both tracks have yielded a few concretely different replayable strategies with supporting and contradictory cases. We can run many more cheap replays once those strategies exist.

**Optimize discovery throughput first. Let GLM and Sol explore independently; refine the evidence into a methodology only afterwards.**
