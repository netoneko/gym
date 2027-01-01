# Gym / Icarus — deterministic compaction and interactive memory debugging

**2027-01-01 — implementation and experiment brief for Claude, followed by GLM and Sol exploration.**

## Objective

Extend Bonsai's useful working horizon on Yoga by increasing the context window to 16–24K and replacing lossy model-generated summaries with deterministic retention and eviction. Keep Meow, the current Bonsai weights, and Socrates. No new inference architecture, language, memory model, or Vibe work.

The runtime should preserve evidence of work rather than ask the small model to reconstruct what happened. Then let GLM and Sol interactively debug failures in the retention policy and test whether they can improve recovery.

## Motivation

In the plain Meow errands, the 12,288-token window triggered synchronous compaction at 9,000 tokens. Six observed compactions across three successful long runs averaged 52.9 seconds. Compaction accounted for roughly 12–35% of their wall time. Only 0–704 prompt tokens were served from cache on those summary requests. The reservation summaries even reversed timestamp comparisons and misremembered cancellation status.

These are selected runs, not population estimates. We have not yet shown that a larger window or deterministic compaction improves task success. The completed recovery matrix had compaction disabled; do not treat its results as evidence about memory management.

## 1. Implement deterministic compaction in Meow

Add an opt-in mode alongside existing summary/background modes, e.g. `MEOW_COMPACT_MODE=deterministic`. Preserve the existing baselines. Use actual tokenizer counts, including template overhead and tool schemas, rather than character estimates. Trigger near 75% occupancy, or earlier if the next prompt plus reserved generation budget would not fit. Recheck after forming the candidate prompt. Start with 12,288, 16,384 and 24,576 tokens; reserve headroom for bounded tool results and completion. Log the effective trigger and target occupancy.

Organize the prompt into three retention classes. This is logical generational memory, not a claim that the KV cache itself has a generational collector.

| Class | Retain |
|---|---|
| Permanent | Original instructions, system prompt, tool schemas, exact current task checklist, unresolved explicit constraints. |
| Working | Latest observed file content and its provenance, relevant exact receipts, distinct errors, known edits and relevant commands, unresolved dependencies. |
| Recent | Last four complete assistant/tool exchange groups initially, plus any outstanding tool call. Keep raw receipts and recent reasoning where supported. |

Keep the complete append-only journal outside the active prompt. Evict older redundant observations and reasoning first. Deduplicate only identical command/receipt groups with compatible state and provenance; retain count and first/last occurrence. Do not infer that empty or repeated output means no work was done. Never delete a pending tool call or orphan a receipt. Render retained material in chronological order with correct chat-template roles and tool-call IDs; represent older archived evidence in an explicitly labeled deterministic ledger if necessary. Never insert invented assistant/tool messages.

### File-aware retention

Use the newly added read_file/edit_file tools when present. Record path, exact bytes/text or bounded observed ranges, version/digest where known, offset, provenance and read/receipt status. An exact edit can update a cached observation only if the prior version, complete affected range and exact precondition are known. Otherwise mark the observation stale rather than reconstruct missing content. Preserve pagination and truncation markers. An edit receipt proves a transition, not semantic correctness.

Bash, Python and write_text can also mutate files. If the affected paths or versions cannot be established reliably, conservatively invalidate potentially stale observations; do not parse arbitrary shell scripts as if their side effects were known. Sandbox manifests may help detect mutations, but may not expose previously unread file contents to Bonsai or the supervisor. Do not read task inputs on the agent's behalf. Unknown facts stay unknown.

If retained evidence exceeds the budget, archive lower-priority records with stable references and allow explicit recall of already-observed evidence through a small opt-in tool or Socrates operation. Charge recall against the same budget; keep its schema identical across matched arms if enabled. If protected material alone cannot fit, fail explicitly instead of silently truncating the instruction or fabricating facts.

### Implementation invariants

- Deterministic given identical trace, configuration, tokenizer and state. No inference call for compaction.
- Preserve exact task instructions and checklist state; never mark a task done from an edit alone.
- Validate message structure and tool-call pairing after compaction.
- Preserve state snapshots and journal/receipt hashes; archive IDs are stable. Never rewrite historical receipts.
- Account separately for retained input, archived input, cache hits, prefill, decode, compaction CPU time and recall cost. A changed earlier prefix may force a new prefill; do not claim KV reuse unless measured.
- Keep full trace replay working. On rollback restore model prefix, sandbox, tasks, read history and compaction ledger together.
- No irreversible external side effects. Test in disposable local sandboxes.

Tests: exact duplicate and distinct receipts, same command after changed state, paginated reads, failed/refused edit, stale versions, opaque shell mutation, pending multi-tool exchanges, repeated compaction, UTF-8, oversized receipts, protected material exceeding budget, deterministic replay and unchanged behavior with mode disabled. Test on the actual Yoga/Akuma runtime.

## 2. Measure before adding supervisors

Use existing task fixtures, Bonsai 9B quantization, sampling and harness. Same model, seed, machine, task, tools and deadlines for paired arms. Freeze configuration and cases first. Keep sealed evaluation cases closed.

Target matrix:

| Context | Existing summary | Deterministic | No compaction |
|---|---|---|---|
| 12K | A | B | C |
| 16K | D | E | F |
| 24K | G | H | I |

Start with A, E, F, H, I as a practical smoke round on Yoga (six existing local errands, one identical seed per arm). Complete remaining cells and add seeds only after confirming instrumentation and correctness. One seed is exploratory. Include some longer tasks that actually reach the threshold; report trigger incidence and do not claim a benefit for a policy that never ran.

Primary deadline: 600 seconds wall clock from task start through final output, including prefill, compactions and tools. Use the same normal-request cap in every arm (initially 60 to match plain errands), record cap hits separately, and report a follow-up matched higher-cap run if the cap dominates. No-compaction must stop explicitly at context exhaustion; no hidden server truncation. Record actual allocated KV memory/RSS, prefill and decode rates and failures to fit on Yoga. Keep quantization and server options fixed except context size.

Primary outcome: wholly correct, completed jobs per minute (also completion rate within deadline). Secondary: correct parts, earlier work preserved, tool calls and repeated command/receipt pairs, context high-water mark, compaction count, wall latency, token and cache accounting, rereads/recalls, wrong or missing evidence and memory footprint. Save failures as well as successes. Distinguish artifact correctness from completed task and from local step repair.

## 3. GLM and Sol — interactive memory debugging

Only after the first deterministic baseline runs. Use the planned Icarus seats (GLM via goose on Yoga, Sol via Codex on Ryzen), independently. Choose 6–10 development failures: e.g. rereading previously observed files, stale observations after edit, repeating an already failed operation, forgetting a constraint, or accepting a wrong result after eviction. Include matched non-compacted controls to avoid blaming memory for ordinary model failures.

Expose a bounded Socrates view:
- Context occupancy and reserved budget, active prompt segments and provenance, eviction/deduplication decisions and reasons, archived receipt IDs, task checklist and recent state changes.
- Inspect/compare the prompt and journal immediately before and after compaction; inspect evidence already observed by the agent.
- At a checkpoint, branch with a deterministic retention variant, pin an already-observed record, recall a receipt, or vary the recent-turn window/target occupancy. Allow existing sampling recovery strategies separately; distinguish live switch from actual rewind/prefill.
- Journal every intervention with policy parameters, checkpoint, model prefix, restore cost and outcome. Hash the complete recipe; never conflate different memory policies in cache keys.

No arbitrary commands, replacement text, solution hints, hidden grader information, unread file contents or direct task edits from the supervisor. They may alter the retention/recovery strategy, not solve the problem for Bonsai. A pin/recall cannot introduce a new fact. All arms receive the same observable evidence and memory actions; no silent extra context.

### Compare under matched budgets

1. Fixed deterministic retention.
2. Fixed observable rule (e.g. pin relevant observed evidence after a stale/missing receipt).
3. Random eligible intervention.
4. GLM-guided memory/recovery.
5. Sol-guided memory/recovery.

Use no more than eight branches per failure and an identical enforced wall-clock cap for matched recovery arms; record both Bonsai and supervisor time/tokens. Record candidate and rejected interventions, not just successful branches. Start from the same saved state (including sandbox) and use same-seed unmodified twins where meaningful. Include overhead of checkpoint restoration, extra prefill, recalls and failed branches.

Score post-intervention local recovery, preservation of prior correct work, final completion, combined cost and right jobs/minute. Ask supervisors to record hypotheses and observations; derive simple deterministic proxy rules from diaries. Freeze rules before confirmation on fresh cases. Distinguish whether gains arise from larger context, deterministic memory, selecting better evidence, sampling changes or a combination.

## Deliverables

- Opt-in deterministic mode and tests in Meow, synchronized with the canonical repo.
- Versioned memory ledger, instrumentation and Socrates replay/inspection support.
- Frozen experiment plan, machine/model/configuration hashes, raw receipts, results and a few actual memory/recovery branch visualizations.
- GLM/Sol adapter and example journals after baseline validation; no learned controller until guided choices beat simple controls.

Use existing implementation paths and keep scope small: `experiments/tbench/meow.py`, `filetools.py`, `automaton.py`, Socrates and existing recovery/live journal infrastructure.

References (Gym main at 6357150): [Meow tools](https://github.com/netoneko/gym/blob/6357150/docs/meow-file-tools.md), [Socrates](https://github.com/netoneko/gym/blob/6357150/docs/socrates.md), [Icarus draft](https://github.com/netoneko/gym/blob/6357150/docs/plan-icarus.md), [errands](https://github.com/netoneko/gym/blob/6357150/docs/errands-collected.md), [recovery matrix](https://github.com/netoneko/gym/blob/6357150/docs/recovery-dev.md).
