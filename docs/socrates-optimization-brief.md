# GymVM: make Socrates fast, then make its searches useful

**Handoff — 31 December 2026.** Baseline Gym main `7ca947b2aa8d5ead4708de4972995927fcdab079`. Read AGENTS.md, docs/socrates.md, docs/plan-dogfood.md and docs/preliminary-20261231.md. Both previous experiments were stopped after the user saw partial results. Preserve them as exploratory data; do not pool them with a modified protocol.

## 1. Decision

Optimize the debugger's checkpoint path before trying another neural intervention. Replay existing journals to demonstrate a behavior-preserving performance gain, then use cheaper branches to collect matched counterfactual data. Let GLM direct the investigation using higher-level operations informed by observed friction, not by a speculative redesign.

Keep receipt fusion on hold. Its 43/288 main runs eliminated most immediate rereads but did not show an end-to-end speedup; quiet fusion was 9% slower in the paired estimate, with wide uncertainty. The isolated step test was not run. Revisit only under a separate fresh plan.

## 2. Why this is our first credible optimization target

The stopped dogfood experiment has 16/24 completed hunts. On the five cases tested in all arms: random search recovered 3, GLM-directed search 2, GLM with edits 2. These are single-decision repairs, not completed jobs. No evidence yet that GLM beats random search. Only one unfinished attempt changed activations; most edits were forced tokens carrying instructions.

Socrates command timings from evidence/dogfood/hunts-preliminary.txt and raw journals:

| Operation | Calls | Wall time |
|---|---:|---:|
| seek | 89 | 1,278.7 s |
| load | 46 | 759.7 s |
| run | 145 | 669.8 s |
| all other commands | — | 28.3 s |

Load + seek: 74.5% of 2,736.5 s of debugger command wall time. Within individual hunts, 26 seek calls revisited a previously visited (trace/turn, offset), and 11 load calls revisited a previously loaded turn. Their recorded elapsed times total 557.2 s, or 20.4% of debugger time. This is a retrospective opportunity estimate, not measured savings; repeated load/seek work may overlap in the implementation and cache restores cost time. Total hunt wall time is 6,329 s, including 3,555 s of GLM requests, so even ideal removal of all repeated load/seek time alone would save at most about 8.8% of overall hunt time in this corpus.

Root cause: sage/sage/src/debug.rs, Port::checkpoint(text), resets the model, advances the entire known token prefix, then snapshots. sage/sage-socrates/src/engine.rs calls it from seek. Repeated navigation rebuilds immutable neural state, although the debugger already has snapshot/restore support.

## 3. Phase A — checkpoint cache

### A1: exact checkpoint reuse

Implement a small bounded **in-memory cache** of immutable unmodified checkpoints. Prefer the existing Sage Port/Checkpoint/Snapshot abstractions. No disk snapshots, new GPU kernels, activation approximations or changes to sampling. Inspect current Snapshot ownership and allocation before choosing Rc/Arc or another sharing strategy: cloning an underlying large state may cost as much as restoring it. Measure actual bytes including recurrent state, KV and any backend buffers; do not assume old snapshot-size estimates are constant.

Key validity by the exact token prefix, model/config/backend/session identity, and relevant template/tokenizer provenance. Trace name, turn and offset are useful lookup metadata but not a sufficient equality proof. Restrict cache lifetime to a compatible Port/session. Use exact ID equality for hits or collision verification. Never cache a branch's edited state as an unedited checkpoint.

**Preserve the debugger boundary exactly:** the existing checkpoint reads all but the last token and stores that last token as next. That token must stay unread so breakpoints and edits apply at the same place. Preserve logit availability, recurrence, position IDs, sampling behavior, branch isolation, and state reset semantics. Seed belongs to branch behavior, not the unedited checkpoint identity, unless state actually includes sampler dependence.

Start with a byte-bounded LRU, configurable off/size, small default chosen from measured costs and actual Yoga/Ryzen memory headroom. Explicitly account for live referenced checkpoints even after eviction. No unbounded cache, swapping, or surprise GPU memory use. Measure cache lookup, allocation, restore, eviction and copy costs. If an exact hit can use a retained immutable checkpoint directly, do not needlessly restore until computation requires it.

### A2: nearest compatible prefix (only after A1 parity)

On a miss, find the longest cached unedited state whose *already consumed* tokens are an exact prefix of the desired consumed prefix. Restore, prefill only remaining known IDs and snapshot, while leaving the target last token unread. This is an optimization of forward replay, **not** recurrent-state truncation. Never use a checkpoint later than the destination or one whose prefix differs at any token. Fall back to reset/full replay when incompatible or more expensive.

Because recurrent models and GPU batching can differ numerically when the prefill is split, verify parity independently of A1. If logits/tokens/breakpoint behavior diverge materially, disable A2 and retain only exact hits. Do not relax correctness thresholds after seeing data.

## 4. Phase A benchmark: same journal, same decisions

Use the 16 completed dogfood journals, exact source traces, model and runtime settings as a development performance workload. Reconstruct the command sequence from evidence/dogfood/hunts-preliminary.jsonl.xz; no new GLM requests or executing host commands. Preserve intervening seed/reset/force/breakpoint/inspect operations, and replay controlled branches against disposable sandbox copies as needed. Exclude mismatched/unreconstructable traces transparently. Freeze benchmark commands and budgets.

Unit tests: exact hit/miss, alternate offsets, shared prefix, different prefix with same length, empty/short input handling, session/model invalidation, eviction, memory limit, independent edited/unedited branches, preserved final unread token, failed restores, and deterministic fallback. Test repeated seeded branch output after cache hits and after evictions.

Compare cache off, exact-hit cache, and optional prefix reuse on the same machine and same journals. Interleave repeated runs, warm-up separately, reset cache per journal for cold measurements, and optionally report warm reuse separately. Pin model hash, llama revision, context, batch sizes, GPU/backend and threads. Test a second machine if available, not concurrently with another GPU owner.

**Correctness gate:** identical output token IDs/actions/receipts, matching breakpoint locations and edit timing, no-op vs unchanged branch parity and logits/activation tolerances established from repeated unchanged baseline runs before the experiment. Differences in timestamps and timing fields are expected. Report numerical deviations. Any unexplained divergence blocks recommending that cache mode.

**Primary metric:** paired total journal wall time. Separately report load/seek/restore time, prefill tokens, exact/prefix hits, cache bytes and peak RSS/VRAM, eviction rate, and branch decode speed. Time the entire cache operation, not only the fast lookup. Include cold/short/read-only cases to reveal overhead. Target at least 10% debugger journal wall-time reduction for exact reuse with no semantic regression or problematic memory growth; this is a proposed engineering gate, not a guaranteed result. Report smaller measured gains honestly.

Record benchmark invocations per AGENTS.md; run fmt/test/clippy and real-model smoke. Deliver implementation, replay report and raw timing/parity evidence before expanding scope. Keep stock default until reviewed.

## 5. Phase B — cheaper branch exploration and GLM feedback

Begin after the parity gate, using either the winning cache mode or the unchanged debugger. This is a separate new plan, not a continuation of the stopped hunt experiment.

### B1: get the user's feedback

Read existing GLM diaries and command journals first. Ask GLM for a ranked usability report based on what it actually encountered, without suggesting a feature wish list. Quantify related delays and failures. Already observed: 16/40 force calls rejected by the eight-token limit, mislabeled as "words"; 6.80 million cumulative GLM prompt tokens and 222,587 completion tokens across guided hunts (repeated input context, not distinct text); only one interrupted activation experiment. Fix the token/word terminology and provide a tokenizer count/preflight if the evidence supports it. No automatic expansion of the intervention budget.

Test a compact debugger interface after reviewing feedback. Candidate: one bounded operation that explores several seeds/checkpoints, returns concise action/outcome summaries and branch IDs, with full trace available on request. Let GLM choose the search region and inspect promising cases rather than issuing every low-level command. Do not let summaries hide errors, provide a hidden grader's answer, or turn GLM into the solver. Preserve all raw journals.

### B2: random search as data production

Use the original failed look cases as discovery material, with a frozen selection including several failure families. Select eligible checkpoint windows and seed sets before exploring; do not cherry-pick successes. Generate multiple unedited branches from exact common prefixes in isolated sandboxes. Begin with a small matched budget (e.g. 8 cases × 16 branches of resampling, subject to measured costs; record exclusions). Preserve both successes and failures. Score local decision repair separately from whole-job completion; continue verified repaired branches through the stock runner only when full-job continuation is available and correctly reconstructed. No hidden reference commands exposed to GLM.

For every branch retain prefix ID/hash, accurate consumed-token offset, seed/settings, raw output IDs, action/receipt, checkpoint provenance, hidden outcome, wall time and cost. Capture matched activation/logit rows on demand, not all layers for every token. Compare success/failure within a common unedited prefix. Identical prefix means identical pre-branch state: look for divergence after different sampled tokens, or across independently labeled checkpoint contexts; do not claim that a pre-sampling activation predicts which random seed will succeed.

### B3: evaluate intelligent exploration

Freeze a fresh validation cohort and budgets before comparing unguided seeded search, GLM-directed high-level exploration (no edits), and optionally a separately labeled intervention arm. Equalize eligible checkpoint/seed space, executed branch count, Bonsai-generated-token limits and evaluation horizon. Include GLM cost and time in end-to-end metrics; report debugger-only time separately. Count failed, abandoned and refused tries. Compare external repair/full-completion, branches/tokens/time to first success, and cost. Random can win. If activation edits are tried, compare identical checkpoint/seed unchanged and norm-matched random/no-op interventions; separate instructions supplied by GLM from neural recovery.

Only after candidate activation regions/directions exist, freeze a held-out causal validation protocol. Do not infer causal neurons merely from recovered traces.

## 6. Stop conditions

- Phase A parity failure: fix or abandon cache variant, do not explain away numerical errors.
- Cache saves no real time: record negative result and keep stock.
- GLM's search does not beat simple search at comparable cost: retain random branch corpus and debugger feedback; do not build a larger GLM supervisor merely to justify it.
- No useful activation contrast: report that result instead of steering arbitrary tensors.

Keep Bonsai as the model under test, existing isolated sandbox rules and GPU ownership limits. Coordinate machines before launch. No access to the trashcan PC, no new JIT/DSL/graph, no production steering, no mandatory lists. Deliver the smallest tested improvement first.

Sources: docs/preliminary-20261231.md, evidence/dogfood/hunts-preliminary.{txt,jsonl.xz}, sage/sage/src/debug.rs, sage/sage-socrates/src/engine.rs, and agents/oofs.md at the baseline commit.
