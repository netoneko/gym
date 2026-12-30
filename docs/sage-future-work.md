# Gym — inference-native task memory and Sage
**Research notes and future work | 29 December 2026**

Status: **not started**. Design discussion, not implementation or benchmark results. Put this aside until the existing Bonsai task-management mapping and memory experiments have been evaluated. No new experiment is authorized merely by this document.

This is a companion to [bonsai-task-management.md](https://github.com/netoneko/gym/blob/main/docs/bonsai-task-management.md), not a replacement for its independently controlled mapping and memory studies. The current research target remains Ternary-Bonsai-2-9B on the Yoga 7 / Radeon 840M. Do not expand the model matrix or introduce GLM as a hidden teacher in these baseline experiments.

## 1. Motivation

The Gym experiments have been moving from raw inference throughput toward the question of how small models perform useful work. A richer agent harness has not obviously solved the problem.

The December 29 Goose matrix ran 50 tasks, three tool configurations and two models, one attempt per cell (300 attempts). Bash-only passed 34/50 with LFM3 and 27/50 with Ministral. Adding webfetch and task tools gave 34/50 and 27/50 respectively. Ministral did not invoke the additional tools. These fixtures are local, and the sample is small. The earlier Meow bash-only runs gave 38/50 with LFM3 and 83/150 with Ministral under different budgets, prompts and inference settings. This is not a controlled harness comparison, and not a Bonsai result; it does suggest that adding model-visible tools by itself may do little for the failure modes we care about.

In the lifecycle experiments, small models sometimes stop before satisfying requirements, and sometimes have already succeeded but continue acting and destroy or invalidate the result. Tool competence, task competence and knowing when to stop are separate properties.

Bonsai's activation experiments show evidence that the eventual decision to stop versus call a tool is readable from the model state. In the bash arm the prompt-word baseline was 66.9% balanced accuracy, the prespecified layer-15 activation 83.7% before thinking and 97.4% after thinking. These are predictions of the observed decision, not of the correct decision or a causal intervention. The companion handoff specifies paired, independently graded states to separate the two.

The next question is whether we can make a model manage a small amount of explicit, authoritative task state without relying on the comparatively difficult behavior of retrieving external memory at the right time. Larger models can choose when to use an external memory tool. For Bonsai, we want the current task state to be visible continuously.

Relevant Gym documents:
- [Goose matrix](https://github.com/netoneko/gym/blob/main/docs/goose-task-matrix.md)
- [Tool combinations](https://github.com/netoneko/gym/blob/main/docs/tool-combinations.md)
- [Lifecycle](https://github.com/netoneko/gym/blob/main/docs/lifecycle.md)
- [Bonsai activation results](https://github.com/netoneko/gym/blob/main/docs/bonsai-tool-activations.md)
- [Bonsai task-management research handoff](https://github.com/netoneko/gym/blob/main/docs/bonsai-task-management.md)
- [Existing speculative tool-result prototype and GPU measurements](https://github.com/netoneko/gym/blob/main/docs/lfm3-gpu-840m.md)

## 2. Task state as a control plane

Execution history is an append-oriented record of what happened. Task memory represents what is relevant now. These are not two copies of the same transcript.

Reserve a fixed capacity for a compact ledger; 256 tokens is the initial engineering hypothesis, not a measured optimum. Sweep 64, 128, 256, 512 and 1,024 on validation. Measure actual Bonsai tokenizer length rather than estimating by characters.

An example (not a fixture-specific prompt):

```yaml
goal: fix intermittent network test
version: 12
tasks:
  - id: T1
    desc: locate failure
    state: done
    evidence: r7
  - id: T2
    desc: patch driver
    state: done
    evidence: r9
  - id: T3
    desc: compile and verify
    state: active
    depends: [T2]
  - id: T4
    desc: regression test
    state: pending
    depends: [T3]
blocked: intermittent timeout
delegation: glm-17 running
next: inspect build result
```

Keep the original user goal and authorization immutable unless the user explicitly revises them. A completion claim is not a verified postcondition. Store evidence references, not entire logs, and distinguish observed, claimed and unknown status where necessary. A command's exit code can establish the command completed successfully, not that all user requirements have been satisfied.

State machine: pending -> active -> done; active <-> blocked; done may reopen if evidence becomes stale or a dependency changes. Start with a simple bounded task table and optional dependency edges. Reopening compilation after a source edit is a useful example; do not pretend arbitrary shell effects can be inferred precisely without observing them. Be conservative about invalidation. The hidden benchmark grader must never populate the ledger.

The authoritative ledger belongs to the runtime. The neural representation is a derived cache. Render the table deterministically in stable order. Set an explicit maximum number of tasks, description length and evidence references; reject or ask for consolidation on overflow, never silently truncate required obligations. Retain completed task evidence until it is safe to summarize or archive.

Example task memory API, provisional naming:

```text
task_add(description, dependencies?)
task_update(id, status, evidence?)
task_remove(id)
```

Removal means retirement from the current active view, not erasure of the trace or original goal. A list/read tool is optional: current state is already visible to the model.

### 2.1 Intercept tools at the inference boundary, not in Meow

The model sees ordinary tool schemas. The inference runtime automatically inserts its own task tools into the chat template if enabled, reserves the tool names, and dispatches calls addressed to those names internally. Other tool calls are passed to Meow as usual.

For an internal task operation:

1. Generate the complete call and validate syntax and arguments.
2. Apply the bounded state transition and record it in an audit log.
3. Advance the task-state version; reject conflicting or stale operations.
4. Render and prefill the new task state using the selected memory mechanism.
5. Insert the appropriate tool receipt/continuation boundary and resume inference.

No extra HTTP round trip to Meow and no extra manager-model invocation are inherently necessary. The model still incurs the tokens and computation needed to emit the tool call. If it cannot learn to use the tools, find out experimentally rather than assume it will. Do not treat an incomplete or speculatively emitted call as a committed operation.

The server may execute several internal calls before returning an answer or an external tool call; impose an internal-call and time budget. Preserve tool-call IDs, template correctness, cancellation, streaming semantics, and accounting. For ordinary stateless chat-completions clients, internal state must be session-scoped or reconstructed from a versioned trace; a request cannot silently inherit another user's task memory. A stateful session protocol can be introduced without requiring Meow to understand the internals.

Keep actual task transitions in the transcript or sidecar audit trace even when internal tool calls are invisible to the ordinary client. Support an opt-out with stock prompt and inference behavior.

## 3. Inference experiment: separate prefill and attention

Follow the earlier Bonsai-only handoff: map task management first, then evaluate memory on stock weights, then reevaluate. Do not conflate neural prediction with a memory intervention.

### 3.1 Establish the effect of state before changing kernels

- Stock Bonsai, no task ledger.
- Length- and schedule-matched plain-text reminders.
- Structured current state appended on changes using normal autoregressive prefill and prefix caching.
- Internal task tools with the same textual state representation. Compare otherwise identical external task tool dispatch to isolate protocol overhead from state quality.
- Full-recompute reference with the current ledger in a fixed prompt region.

Compare automatic state reminders with tool-mediated writes. An old version in appended history is superseded; use explicit versioning and retain only the current ledger at compaction. Where a runtime cannot determine a transition from observed receipts, require the model to propose it. Do not smuggle oracle task knowledge into the controller.

Do not proceed to complex cache mechanisms merely because they are clever. If the conventional task state fails to improve verified outcomes, investigate representation, update quality and the model's ability to follow the tool schema first.

### 3.2 Separately encoded task memory bank

Bonsai 9B has 32 blocks in the pinned model: 8 full-attention blocks (zero-based 3, 7, 11, 15, 19, 23, 27, 31) and 24 Gated DeltaNet blocks. The precise model, GGUF hash, template and build should be pinned as in the existing handoff.

Reserve a bounded task KV bank, with independent prefill through the model, anchored to stable instructions/goal or another documented immutable anchor. Use real token IDs and correct normalization/projection. The bank encoder has its own temporary recurrent and convolution state, not the execution sequence's state. At first, expose the bank only to the existing full-attention blocks. It is not necessary to rewrite the DeltaNet recurrence on each task update: the future sequence can incorporate the new evidence as it runs.

Define position IDs and RoPE alignment explicitly. A physical KV page address is not a position ID. Empty slots must be masked. Specify whether bank queries have their own causal ordering, and never leak future state to earlier tokens. Keep bank versions pinned while live branches reference them.

Two variants:
1. **Joint softmax:** existing queries attend over all accessible execution and task K/V vectors. Separate kernels may combine reductions by log-sum-exp to reproduce a single normalization across both banks.
2. **Separate attention and gate:** compute A = Attn(Q, K_exec, V_exec) and M = Attn(Q, K_task, V_task) independently, then combine them with a fixed, bounded gate (e.g. (1-g) A + g M). The gate, sites and validation sweep are explicit. This is a different operation, not an implementation shortcut for joint softmax. Later learn per-head gates or memory embeddings only if justified by results.

Memory replacement is an **online state transition**, not a retroactive edit of history. If task v1 was active during a previous command, it is perfectly legitimate for those past activations and recurrent state to encode v1. Future tokens should see v2. This is the intended semantics, and must not be confused with full re-prefill as if v2 were always present.

A conventional causal model would need to recompute downstream state after changing a middle token; replacing only K/V in a reserved prefix does not in general preserve equivalence. DeltaNet recurrence makes that problem even stronger for Bonsai, which is why online memory semantics are attractive.

Check bank on/off parity against stock, mask behavior, ordering, version switches at safe boundaries, exact known-answer probes, stale-state probes, task goal reversals, and independently graded action and stop behavior. The model may ignore the new bank or the RoPE layout may not generalize. Neither memory effectiveness nor an untrained gate is established.

### 3.3 Capacity and allocation

For a nominal 16,384-token total budget, one example starting partition is:
- 1,024 tokens instructions/tools;
- 256 task tokens;
- 11,776 execution tokens;
- 3,328 tokens of reserve for upcoming outputs and generation.

This is a design budget, not a measurement. Count the actual template and any immutable anchor, and clarify whether separate bank positions are included in the 16K sequence budget or additive. If a tool output exceeds the rolling reserve, bound it and preserve references to the full artifact; never allow the task table to overflow silently.

The byte cost of a task KV bank is capacity × sum over attention layers of (K width × bytes/K element + V width × bytes/V element), plus alignment, metadata and temporary encoder state. Check actual GGUF dimensions and quantization, not model hidden width by fiat. A two-version publication strategy may need twice the bank space plus scratch. Budget execution KV, DeltaNet state, prefill scratch, branches and model weights separately. Measure allocator high-water marks.

## 4. Concurrent compaction: stop-the-cat pauses

With an explicit task ledger we need not compact only in response to context pressure. Completed subtasks provide opportunities to reclaim execution history while preserving exactly the information still relevant. A long shell command or remote subagent call gives us idle inference time to rebuild a shorter context.

Initially implement conventional exact prefill of a chosen compacted prompt, not CacheBlend or speculative cache surgery.

```text
External tool:   |=============== executing ===================| receipt
Inference:       | select survivors | prefill fresh state | idle| append result
State:             versioned compacted prompt prepared          publish/resume
```

Algorithm:

1. When a real external tool call has been committed and dispatched, snapshot task version, execution epoch and pending call ID.
2. Select compacted history survivors from the task ledger: original goal/constraints, active task requirements, unresolved errors, relevant summaries and evidence, recent turns, and the exact pending tool invocation.
3. Archive evicted history and full receipts to disk (accessible for debugging / optional retrieval). Do not remove completed work whose result is still needed by active dependents. Tag spans by task ID and preserve message/tool role pairs and chronology. Shared evidence may be pinned by multiple tasks.
4. Start prefill of the new compacted execution prompt immediately, rebuilding both attention KV and Gated DeltaNet recurrent/conv state. Reuse an exact common prefix only where valid. The separate task bank remains intact if its version/anchor did not change.
5. Buffer arriving output chunks by call ID. If the tool finishes during prefill, append/replay the real receipt once the new state is ready; do not lose, duplicate or reorder messages. If the result invalidates the survivor selection, restore/replan from the retained old snapshot/trace.
6. At a safepoint, publish the new execution epoch only when it is ready and compatible with current task versions and outstanding calls. Otherwise cancel stale prefill or rebuild. Old states are reclaimable only after all borrowers/branches are done.
7. Resume using the actual response and append fresh execution traces.

This is exact execution **for the compacted prompt**, not a claim that dropping historical text leaves model predictions identical to the full conversation. Compaction changes what the model sees; evaluate retained behavior. Prefer a cheap deterministic survivor selection first. A model-generated summary incurs extra compute and can distort evidence, so test separately. Archiving is part of the real runtime cost.

Policy: use task completion and upcoming long I/O as opportunities; also retain a mandatory pressure trigger based on maximum next interaction size. For 16K, roughly 12–13K occupied is a reasonable starting pressure zone with a 3–4K reserve. A compaction target around 4–6K execution/history tokens is a hypothesis for sustained development, not fixed if active evidence requires more. Test deliberately small 2K/4K contexts and repeated compactions to expose continuity failures.

Timing model: if the tool takes W and preparing plus prefilling compacted context takes C, perfect overlap hides min(W,C); incremental delay relative to a tool-only wait is max(0,C-W). Add publication, result prefill, archive I/O and any contention. Tool commands may themselves demand CPU/GPU, so measure concurrent resource interference. Compared against synchronous compaction the maximum saving is min(W,C), not the full C in every case.

Previous Gym measurements on fast shell tasks found tool runtime on the order of milliseconds while model thinking dominated. Do not expect this to improve tiny commands automatically. Trigger on meaningful long waits, and measure real overlap. For quick tasks it may be preferable to defer compaction or use an exact append-only cache until pressure requires it.

## 5. Speculation and CacheBlend-inspired repair

Gym already has MEOW_BRANCH in the Python harness to generate a continuation on a guessed tool result during execution. It validates the actual response before allowing any command from that branch to run. Retain that as the exact baseline.

Potential extensions, in increasing risk/complexity:

### A. Speculate on task-memory transitions

Predict one or a few likely state outcomes of a pending tool call (build succeeds / fails, dependency ready / blocked). Prefill separate hypothetical task banks while waiting. At the real receipt:
- select a bank only if its canonical state and version match the independently computed legitimate transition;
- otherwise recompute the actual state;
- no task mutation is externally committed based on speculation alone.

The prediction space is much smaller than arbitrary shell output. A ready bank can be used with normal verified inference. This does not imply a speculative continuation generated from that bank is correct if the tool text differs; validate the entire relevant context and continuation separately.

### B. Combine with concurrent compaction

Use the wait first to produce a compacted execution state expected to survive either result. If enough time and memory remain, prefill hypothetical task banks or speculative continuations from that snapshot. Pin versioned state, model/template/config fingerprints and RNG policy for each branch.

Treat resource scheduling explicitly: compaction and speculative decode compete for GPU time and scratch; compare doing neither, each alone, and both under the same limits.

### C. Selective cache repair (research only)

CacheBlend shows that for chunked RAG, merging independently precomputed K/V without respecting cross-chunk attention can lose quality, and that selectively recomputing a fraction of affected tokens can approximate full prefill. This raises the question of repairing speculative branches when a tool result differs partly from its guess.

First use exact reusable token prefixes, not fuzzy text matching. Then, on controlled fixtures only, compare full recompute to approximate attention repair, measuring how many entries must be refreshed and whether task outcomes remain acceptable. Preserve correct positions and alignment. It is not sufficient to patch a few KV rows: Bonsai's 24 DeltaNet blocks also have sequence-dependent recurrent and convolution state, which must be replayed or restored consistently. Arbitrarily keeping a recurrent state from a wrong branch is not an exact technique.

A repaired cache does not prove the already generated speculative output is valid. For exact decoding, verify candidate continuation tokens against actual context with consistent sampling semantics; a simple safe prototype can use greedy verification. Roll back rejected suffixes and don't execute their calls. If a repair is approximate, label it approximate and measure divergences and actual verified success; do not advertise exact speculative decoding or equivalent logits.

Use negative controls (e.g. uname returns Akuma, not the common Linux answer), mismatched status, changed path/line numbers, partial/stale output, failures, and active task changes. Never execute a speculative command before the branch is genuinely accepted. Favor concurrent prefill and task-state speculation before attempting general-purpose CacheBlend transplantation to a hybrid model.

## 6. Experiment matrix and decision gates

All new research stays Bonsai-only until the user decides otherwise. Pin model, weights, template, backend, hardware, context budget, temperature, seeds, task set and code revisions. Use paired independent fixture states with hidden grading, including already-complete vs incomplete, productive vs redundant retries, dependencies becoming stale, conflicting observations, long waits, and tasks which cross repeated compaction. Separate dev/calibration/test by fixture family and task group. Existing runs are baseline context, not new independent evidence.

Suggested ordering, not authorization to begin immediately:

| Stage | Independent comparisons | Question |
|---|---|---|
| 0 | Existing activation mapping handoff | Can we read intent and correct task state, before or after thinking? |
| 1 | Stock / reminder / conventional explicit ledger; external vs internal dispatch | Does current state improve task success? Does the model use the task tools? |
| 2 | Separate task bank, joint vs separately gated attention; capacity sweep | Does inference-native state beat ordinary text without excessive compute? |
| 3 | No compaction / pressure-only synchronous / task-triggered synchronous / task-triggered concurrent | Does history reclamation preserve task continuity and hide prefill latency? |
| 4 | Exact speculative baseline / state-bank speculation / concurrent compaction plus speculation | Is prediction worthwhile on waits, at the same memory budget? |
| 5 | Optional approximate CacheBlend-inspired repair vs exact replay | Is approximation actually useful, particularly in a hybrid model? |

Report stage results separately before combining; activation steering must not leak into the unmodified-weight memory experiment. Use same prompts/limits/seeds where possible, matched byte/token/time budgets, and clearly identify extra tools or manager requests. Report pass rates and paired uncertainty, premature stops, late regressions, repeated commands, state errors and contradictory evidence. For timings: time to first useful action, task completions/hour, tokens and calls/task, cold and warm prefill, state-update latency, overlapped wall time, stalls, CPU/GPU utilization, memory peak, number of compactions and branch accept/reject rates. Log actual execution separately from computed estimates. A synthetic long-wait improvement alone does not establish gains in realistic development.

Before touching Sage, reevaluate what is worth building and what should simply remain a Gym experiment. A null result is valuable.

## 7. Sage — a possible future Rust runtime

The name: Sage, in the spirit of Maven and the old Java ecosystem. The joke has become an architecture: concurrent garbage collection, memory pressure, safepoints, speculation and deoptimization — for a cat agent.

Sage would be a Rust wrapper over a deliberately bounded subset of llama.cpp, a coherent build system, and eventually an inference runtime SDK for Akuma. It is not another agent harness. It should not be built before the experiments tell us which capabilities deserve to survive.

**Decided 29 December 2026:** Sage lives in this repository, as a workspace member beside the `gym` crate, and its Cargo build doubles as the
build system of the repository. The executable is `sage`; Socrates is another name for the same project in conversation, not a second binary.
Sage must not depend on `gym` or on anything in `experiments/`, so that it can be extracted later. Gym may depend on Sage. The order in section 10
stands: nothing is built before the experiments are evaluated.

Proposed layering (names and API provisional):

```text
Akuma / Linux                 execution substrate
   Sage                       inference, model state, memory lifecycle
      sage-sys                narrow FFI; native build integration
      sage                    safe Rust API and session abstractions
      sage-server             optional HTTP/service integration
   Meow                       agent loop, external tools, process composition
   Gym                        controlled experiments and training data
```

Sage works without Meow. Meow works with GLM or another remote provider without Sage. Gym remains the place for experimental code and evidence rather than turning Sage's public API into an inventory of speculative optimizations.

### 7.1 Build and dependency policy

Use Cargo as the build interface. build.rs should compile/link the pinned native sources and choose CPU/HIP/other supported backends based on explicit Cargo features or documented configuration. Invoke native compiler/build tools directly if required; avoid a Bash script as the build interface. A standard build may still use CMake, cc, or a host compiler internally. Do not imply the C++ dependency becomes magically pure Rust.

Start with upstream/pinned llama.cpp (and any known necessary Akuma fork patches). Identify the exported operations Sage needs; hide the other entry points behind its private FFI shim. Maintain reproducible source lists, versions/ABI checks and backend tests. Audit build dependencies and keep upstream license notices. Once the API is stable, measure and prune unused source paths, tools and optional features rather than prematurely maintaining a hard fork; code size reduction and dead-stripping must be measured.

Potential retained responsibilities:
- model loading, tokenizers and chat templates;
- model/session configuration;
- prefill, decode, sampling, logits;
- sequence/position and KV/recurrent checkpoint operations;
- bounded memory arenas, static capacity planning, readback/probes when needed;
- optional internal tools, task-ledger versions and bank prefill;
- exact speculative branch verification, compaction, cancellation and scheduling;
- CPU/GPU backend dispatch and instrumentation.

Use feature gates so research mechanisms cannot accidentally alter default inference semantics. Keep ordinary stock API path and parity tests. Define safe ownership/lifetimes around model handles, asynchronous backend work and cache pages; maintain clear cleanup and failure behavior. Do not promise static allocation for the entire native runtime until audited and measured; fixed-capacity Rust structures alone do not prove allocations below FFI are bounded or eliminated.

CLI branding, deliberately reminiscent of HotSpot (proposed syntax, not implemented):

```text
sage-server -XX:MaxTaskMemory=256 \
  -XX:+UseSageGC \
  -XX:+SageConcurrentPrefill \
  -XX:+UseSpeculativeToolExecution \
  -XX:+PrintGCDetails
```

Possible log events:
```text
[GC (Task completed) execution 12288 tokens -> 4096 tokens; concurrent]
[Task bank v17 published]
[Speculation rejected: deoptimizing]
```

The names are illustrative; semantics, units and defaults must be unambiguous. Memory is not actually Java's garbage collector, and the implementation should stay small.

## 8. Meow rewrite, delegation and future trace training

There is already a Rust Meow implementation. Rebuilding against meow.py as the behavioral reference is plausible now that we understand the requirements better. This is independent of Sage and should not be bundled into the first experiment.

Target a statically bounded Rust agent with a known context size, bounded output, reusable request/response buffers and no allocation per turn if achievable. A rough target for the harness alone at 16K is around 1 MiB of mutable working memory (not an RSS benchmark; excludes model, native inference buffers, executable mappings, networking/TLS and Bash subprocesses). Bound serialized byte length as well as token count. Preserve the minimal external tool loop. Treat current meow.py behavior and existing fixtures as reference, not a reason to port every historical experiment into the production loop.

Subagents are separate Meow processes or services, not in-process agent slots and not a scheduler inside Meow. The parent can invoke another Meow with a backend/model and task via Bash or a simple service tool:

```text
meow --backend glm --task "Investigate the intermittent test failure"
```

The example is an interface idea, not current CLI syntax. A one-shot subprocess returns a result and evidence; a service can retain its own context for follow-ups. Use normal OS process management, independent allocation budgets, cancellation and timeouts; optional Akuma boxes provide workspace isolation. Model/backend credentials and permissions should be scoped to each instance. Don't accidentally share writable worktrees between concurrent agents; specify read-only investigation or isolated copies and explicit patch integration when appropriate. Remote delegation only with authorized data and endpoint configuration, respecting credential redaction.

Delegation itself is a regular task-state transition; Sage should not know how GLM or Bash works. Meow remains model-agnostic, and a parent can use Sage internally while requesting external assistance through Meow. Escalation experiments can test recognition of failure vs premature escalation separately from the ability to perform a task.

Keep trace records from real use: task ID, model/checkpoint/settings, initial user goal/constraints, Bonsai actions and results, task-state versions and evidence, delegation reason and context, GLM trajectory and verified outcome. This gives candidate training examples for recovery, solving failed tasks, task updates, and when to delegate. Retain only authorized data and confirm applicable provider/model terms before using remote output for training. Distinguish primary agent claims from ground truth; do not train on all apparent successes indiscriminately. Group splits by task and repo/template, avoid duplication or evaluating on the same traces used to learn.

Longer-term: supervised fine-tuning or learned memory tokens/gates, training based on verified trajectories, calibration of escalation. No training or GLM-assisted labeling in the initial same-model controlled memory arms. Collecting evidence is useful even if no training is ever performed.

## 9. Research precedents and limitations

- **[MemGPT: Towards LLMs as Operating Systems](https://arxiv.org/abs/2310.08560)** (2023), §§2.1–2.2, Fig. 3: read-only instructions, mutable working context accessed by functions, FIFO history and external memory. It warns of memory pressure (example 70%) and supports immediate continued inference after functions. Its working context is prompt text managed outside the model, not a separately prefilled KV bank. Adopt the explicit memory API and pressure concept, not necessarily external retrieval.
- **[LongMem: Augmenting Language Models with Long-Term Memory](https://arxiv.org/abs/2306.07174)** (2023), §§2.1–2.3, equations 2–3: a frozen backbone encodes past K/V, a trained residual SideNet consumes them, retrieves relevant pairs and uses a learned per-head combination of memory and ordinary attention. A bounded always-visible bank may avoid retrieval, but untrained native attention/gates in Bonsai are a different mechanism that requires evaluation.
- **[Can Agent Memory Systems Track Evolving State? (StateMem)](https://arxiv.org/abs/2608.19652v2)** (December 2026 revision), §§5.1–5.3: model-encoded state units, explicit supersession and dependency relationships, deterministic invalidation of dependent state, rendered into prompts. Qwen3.5-9B current-state accuracy 0.149 -> 0.233 vs strongest memory-system baseline on their benchmark. The full method uses a separate LLM extraction call per turn; internal structured state operations may avoid that extra call. These are not Bonsai or shell-agent results.
- **[CacheBlend: Fast Large Language Model Serving for RAG with Cached Knowledge Fusion](https://arxiv.org/abs/2405.16444)** (2024), §§4.2–4.3: independently cached chunks lose contextual dependencies; selective recomputation of high-KV-deviation tokens restores much of the quality on tested RAG workloads, empirically often 10–20% recompute. Reported TTFT and throughput gains are configuration-specific, not an estimate for Bonsai. Does not establish safe cache surgery in hybrid recurrent systems or certify already generated speculative tokens. The alternative online-memory semantics in this design intentionally preserve historical state rather than pretending a new ledger always existed.
- **[Recurrent Memory Transformer](https://arxiv.org/abs/2207.06881)** (2022): trained memory tokens pass state between segments; motivates learned memory only as future work.
- **[Lost in the Middle](https://arxiv.org/abs/2307.03172)** (2023): models may fail to make effective use of information in long prompts even when present. Does not prove the proposed bank improves task execution.
- **[ProSPECT](https://arxiv.org/abs/2612.12854)** (2026): tracks progress using evidence and consistency checks; useful precedent for distinguishing action from progress, not an inference-native memory implementation.

The proposed combination is inspired by these lines of work; it is not a reproduction of any one system and no novelty claim beyond the particular experimental design has been established through a comprehensive literature review. Results from the papers have not been reproduced in Gym.

### Settings Sage should have, from the text-only experiments

A client of llama-server can only approximate these; Sage owns the loop. All are settings, not constants.

- **No silent stop.** A reply without a tool call ends a task only with a verdict, done or blocked. Otherwise ask again with the open tasks listed, three times by default, then give up and say so. Tried first as `askN` in
  [the task memory experiment](task-memory.md).
- **No third fruitless call.** The same call with the same result twice in a row is answered by the runtime, not run (`catch`). Later perhaps by steering the activations in place of a message.
- **Thinking ends at a sentence.** A soft budget, then the end of the sentence, with a hard limit a little later. A fixed limit of 32 tokens cut 374 of 919 thoughts in the middle.
- **A thinking budget for each decision**: more before a stop than before the next `ls`.
- **A limit on every reply.** Two endless ones of over 10,000 tokens cost ten minutes in the fifty tasks.

**Middleware.** Rules between the model and the client, each switched on by the tools the client lists. A rule may add a turn or hold a call back. How to structure them is open. The first added turn: if there is a tool for a task list, "start by
building a list of tasks" with that tool's name follows the request, because the 9B ignored the same advice in the system prompt in both of the first Malice Mizer runs. In meow for now as `MEOW_CATCH=tasks`.

```
        client (meow)                        Sage (runtime)
 ┌────────────────────────┐      ┌───────────────────────────────────┐
 │ the request            │      │            MIDDLEWARE             │
 │ + tool list:           │      │                                   │
 │   bash python tasks    │─────>│ 1. BEFORE the model               │
 └────────────────────────┘      │    client has a task tool?        │
             ^                   │    add a turn: "Start by building │
             │                   │    a list of tasks"               │
             │                   │    output says a file is missing? │
             │                   │    add a note to it               │
             │                   │                 │                 │
             │                   │                 v                 │
             │                   │          ┌─────────────┐          │
             │                   │   ┌─────>│  the model  │          │
             │                   │   │      └──────┬──────┘          │
             │                   │   │             │ reply           │
             │                   │   │             v                 │
             │                   │   │  2. AFTER the model           │
             │                   │   │  ┌─────────────────────────┐  │
             │                   │   │  │ Python inside bash?     │  │
             │                   │   │  │ same call, no effect?   │  │
             │                   │   │  │ stopped, tasks open?    │  │
             │                   │   │  └───┬─────────────────┬───┘  │
             │                   │   │  yes │              no │      │
             │                   │   │      v                 │      │
             │                   │   │  hold it back,         │      │
             │                   │   └─ say why, try again    │      │
             │                   │                            │      │
             │                   └────────────────────────────┼──────┘
             │                                                │
             │      good reply + the held-back turns          │
             └────────────────────────────────────────────────┘
```

The client runs the call and returns its output with the whole conversation, held-back turns included; then it starts again at 1. The task-list turn is added once a request. "Try again" has a limit (three times for open tasks), after which the
reply goes through as it is. None of this is in Sage yet: meow has the task list, the Python rule and the question about open tasks; the rules for repeats and missing files are in the runner of [the task memory experiment](task-memory.md).

**Hold back the model's own bad calls.** The runtime reads a tool call before the client does, and every request lists the client's tools. So a call that should not run is never sent: the runtime answers it itself and the model writes another.
The client sees only the good one. First uses: Python source inside a `bash` command when the list has a `python` tool ("call the python tool to execute Python"), and an identical call repeated without effect. If the list has no better tool, the call goes through.
The runtime then has turns the client does not know. It sends them along in an extra field of the reply: meow keeps a reply as it came and returns it with the next request, so the turns come back by themselves, the prompt can be
rebuilt exactly, and Sage need not remember conversations or survive its own restart. A client that drops unknown fields still returns the id of the tool call, which can be the key to a copy Sage keeps (not checked with Goose). meow has the Python rule for now as `MEOW_CATCH=python`, to see whether it helps at all.

### Prior art, audio

- And One, *Bodypop* (2006): "Military Fashion Show", "Enjoy the Unknown". Listened to while the held-out set was sealed.
- Ashbury Heights, "Derrick Is a Strange Machine". Listened to while Sage v0 was being built.
- Ashbury Heights, "Crescendo". Listened to while the 9B looked for three Malice Mizer songs.

Not reproduced in Gym either.

## 10. Where to leave this

The immediate priority is to finish the existing Bonsai mapping and independent memory study, report results, and reevaluate. No need to start a crate, rewrite Meow, or implement CacheBlend repair now.

If there is a payoff, the order is simple: prove task state helps, justify independent memory prefill, make compaction concurrent at real wait boundaries, and only then specialize speculative mechanisms and package the worthwhile subset as Sage.

The runtime disease is terminal. At least it has a roadmap.
