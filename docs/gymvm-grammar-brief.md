# GymVM: grammar-driven transition profiling

**Handoff to Claude / Opus — 30 December 2026**

## 1. Decision

Build a small, passive execution-state observer in Sage, using the Rust **`ebnf` crate** to read a declarative grammar. Use Socrates and the existing profiler to investigate how Bonsai transitions between grammar states. Reassess the design after fresh measurements.

This is an experiment in neural execution, not a new agent harness, a new language, or an attempt to implement a full workflow scheduler. Keep the existing task store and ordinary tool calls. Start with flat task lists. Task graphs are a promising emergent architectural idea, not a current implementation requirement. Shriek remains an idea only; there is no plan to build it.

## 2. Why this, now

The latest profiler report at commit [5606203](https://github.com/netoneko/gym/commit/5606203514fb8ccc92c7d01243afa40b6835f9bd) changes the priorities:

- Bonsai followed its stated next action in 443 of 444 labelled turns. All 63 multipart opening thoughts enumerated their parts, but only 9 mentioned a checklist.
- The existing probe separates ADD from bash after the thought (AUC 0.96). It does not reliably diagnose latent planning before the first word in long jobs. No missed-list opening had ADD as its strongest class after the thought (0/53). This is not evidence of a neural ADD instruction waiting to be executed.
- Rewind experiments found a sharp punctuation boundary in only one of four selected jobs. Two others showed no confirmed single-token boundary; the fourth had no checklist continuation anywhere tested. A promise to make a list is not a successful ADD receipt.
- Of 63 multipart jobs, 4/10 with lists and 38/53 without lists were graded correct. Four same-job, different-seed pairs showed no changed outcome. This is observational, confounded by job difficulty, selection and turn limits; it proves neither a benefit nor a harm from lists.
- Ryzen and Yoga/Akuma activation measurements agree closely in the tested configuration (cosine 0.9999; worst token 0.998). Pooling the machines is plausible with versioned provenance and equivalence checks, not a claim of equivalence across architectures or models.

The comma intervention's preregistered gate failed: do not silently revive that trial. Complete the pending promise-fulfilment check, exploratory continuation-word sweep (also, now, therefore, etc.), and dense per-token reader pass; report concrete outcomes when they arrive. Do not treat exploratory winners as confirmed findings.

Our question is broader: **can we identify and eventually control the transition between meaningful execution states, rather than just increase the rate of tool calls?**

## 3. Implement the grammar observer

Read the current Sage and Socrates code before changing anything. Reuse the task-store events, lifecycle tracker, replay and branch isolation already present. Do not create a parallel task store.

Use [ebnf](https://docs.rs/ebnf/latest/ebnf/) to parse grammar files into a grammar AST. Select a supported syntax, pin the dependency and check its licence. Compile a deliberately regular subset (nonrecursive rule references, sequencing, alternation, optionality, repetition) into an epsilon-NFA, then optionally a DFA. Reject recursion, unsupported nodes, unresolved references and excessive state expansion with useful diagnostics. A small NFA with an active-state bitset is sufficient if simpler than determinization. Keep named production/edge provenance even when multiple grammar paths reach the same automaton state. The crate parses grammar descriptions; it does not itself supply the runtime observer.

Prefer readable Rust, explicit enums and compact state. Do not introduce a generic parser generator, a new DSL, a GPU kernel or a JIT for this observer. Consider `regex-automata` only if it materially simplifies the backend; there is no need to encode event enums as text simply to use a regex engine. A small table-driven backend is fine.

### Illustrative grammars

The following is a research grammar, not an assertion about Bonsai's internal architecture. Adjust terminal names to actual events and test the syntax against the pinned crate.

```ebnf
session ::= (turn | task_event)* finish;
turn ::= think* invoke (success | failure);
task_event ::= add | update | done | list;
finish ::= reply;
```

And a separate, stricter **hypothesized** task lifecycle for deliberately simple benchmark tasks:

```ebnf
task ::= add work verify (done | blocked);
work ::= (think | invoke (success | failure) | update)*;
verify ::= check (work check)*;
```

These are sketches. A real session may add several tasks before working on any, revisit an earlier task, reply with a legitimate blocked outcome, perform work without creating a list, or write output before updating the list. Do not mistake deviations from the strict research grammar for actual correctness failures. Use a session-level trace and a per-task observer keyed by task ID when there is reliable attribution. If attribution is unavailable, record unknown; do not invent task identity from an arbitrary bash/write call. No graph representation.

Distinguish an attempted tool call, a parsed/accepted call, the actual result and the committed task-store mutation. A successful write receipt is not proof that the requested content is right. Verification should be a separately recorded event only when there is actual evidence of a check. A thought or keyword is not evidence of external execution. Do not manufacture THINK/VERIFY events from a probe to then train a probe on them. Use reasoning/text spans as observations, with uncertain semantic labels kept separate.

### Runtime interface (suggested, not mandated)

```rust
observer.advance(event);          // records candidate and actual transition
observer.expected();              // possible next event classes
observer.is_accepting();
observer.checkpoint();            // small independent grammar cursor
observer.restore(checkpoint);
```

In the runtime, grammar syntax and data invariants are different: task existence, pending count, committed completion and legitimate blocked reports depend on the existing store and explicit semantic guards. Keep guards in Rust. Do not require a graph or attempt to express arbitrary task-store semantics in EBNF.

**Observe only.** Do not alter prompts, logits, sampling, tool dispatch, task-store contents, or completion criteria. Record deviations and continue execution; define an explicit diagnostic/resynchronization policy so a first mismatch does not erase the rest of a trace. Retain the original raw events and offsets. Observe pending-task termination and failed/rejected/duplicate transitions. Treat unclassifiable events as unknown, not as convenient successful transitions.

Unit tests: grammar loading and invalid definitions; repeated and optional productions; legal/illegal prefixes; expected-event sets and accepting states; add multiple tasks then close out of order; duplicate completion; blocked report; no-list path; failed write; missing/wrong task ID; snapshot/restore and independent branches; out-of-grammar events and resynchronization. Verify replay determinism for the observer against the same event stream. Measure overhead against disabled observers.

## 4. Transition profiler

A named grammar edge or active-state set becomes a profiling label, not a neural instruction by assumption.

Suggested targets:
- task creation and update; selecting a pending task;
- tool call versus further reasoning versus reply;
- valid task completion versus a false completion;
- tool result to retry, reconsider, continue, report blocked, or finish;
- completion of one task to work on another versus premature termination.

Capture activations and logits around real boundaries (prompt end, throughout reasoning, before emitted tool name and arguments, result receipt/prefill, next decode). Use existing named tensors and Socrates breakpoints/replay. Store transition metadata including event/receipt IDs, task ID or unknown, previous and next state, allowed alternatives, grammar hash, checkpoint/branch ID, token offset, model/weights/tokenizer/prompt/backend hashes, sampling settings, machine, and task-family ID. Preserve raw token offsets and explicit alignment of events to the decode/prefill timeline. Don't claim tool execution occurred at the earliest token announcing it.

Profile transition *regions*, including gradual changes and windows with no clear signal. Compare successful and failed continuations of matched prefixes; distinguish intent formation, expression and external commitment. Start with the existing 454-turn corpus where appropriate. Establish labels independently of activation data. Use text-only, token position, remaining budget and simple task-store baselines, shuffled labels and held-out job families. Inspect class balance, errors, confidence/abstention, and the effect of different tool names. Avoid future-token leakage. The observer's predicted allowed events are not labels for what Bonsai actually intends.

Output a compact JSON/JSONL or CSV map of transition-associated activation directions/coordinates and timings, with source run pointers, measured uncertainty and confounds. No claim of causal or localized neurons from probe accuracy alone. Keep profiling selectively enabled; log storage and GPU overhead.

## 5. Controlled experiments and decision gates

A. **First, establish that task memory is useful.** On fresh paired jobs, compare stock Bonsai and the same setup with a correct prepopulated flat list, provided externally rather than requiring ADD to succeed. Add a separately costed text list or planning-prompt control if affordable. Include small local work tasks with clear machine-checkable outcomes, multi-step independent and ordered requests, plain text replies, echo/write controls, intentional tool failures, and a few longer tasks crossing compaction. Keep a clean task-store API; the write tool is a control, not a task tool. Test spontaneous task creation separately, not as part of the prepopulated-list arm. Match time/token/resource budgets, provide sufficient turn headroom in both arms, and report tool-call costs and turn counts. Decide the family split and analysis before looking; compare outcomes within family and seed without treating seeds as independent task families. Score actual results, false completion, premature termination, unfinished tasks, recovery, total tokens, overhead and wall time, not checklist mention rate. A small pilot is fine but does not confirm a general benefit.

B. **Observe and locate.** With the observer, replay old traces and record fresh runs. Establish whether transition profiles generalize to held-out families and add information beyond cheap textual/runtime baselines. Determine what happens in the absence of a list, and whether continuation signals carry across task types. Retain negative results. Assess new word-sweep results only after they land. If the grammar is too strict or ambiguous, adjust the observer and freeze a new revision before a fresh validation batch.

C. **Test cause only when a candidate exists.** At a saved boundary use Socrates to compare unchanged continuation, matched random-direction push, candidate-direction push and cheap textual reminder (or matched token substitution if appropriate). Compare actual valid calls/receipts and completed work, not just speech about future actions. Freeze discovery-based intervention parameters and test new families; use several seeds. Check for needless calls, collateral changes, looping and valid termination. Use isolated simulated tool providers or sandboxed disposable effects; commit at most a selected real branch, never both speculative branches.

D. **Reassess.** If lists do not help even when prepopulated, or transitions cannot yet be identified reliably, report that openly and reconsider objective and grammar. Do not build production steering to justify the experiment. If a causal intervention works, compare its cost and benefit against ordinary text reminders and existing branch selection before proposing a Specter optimization. Continue the original NetBSD benchmark as the aspirational end-to-end target; don't change its thresholds to claim success.

No automatic mask, mandatory continuation, forced task creation, activation injection in production, GPU kernel specialization or weights editing in this brief. The existing research infrastructure can support experiments when the gates are met.

## 6. Emergent architecture — record, do not implement

A mutable task graph may eventually unify several ideas, provided we first demonstrate flat-list execution and reliable transitions:

- **JVM / profiling:** grammar states and edges are analogous to basic blocks and control-flow transitions. Specter might specialize hot paths, guarded by runtime evidence, with rollback/deoptimization.
- **Speculative execution:** independent grammar cursors and task-store snapshots make replay and candidate branching explicit. Tool-result success/failure prefill candidates must be verified against exact actual model input/cache state; do not commit side effects from abandoned branches.
- **Generational compaction:** pending tasks, constraints and live evidence become retention roots; completed history may be reclaimed when safe. A graph could express dependencies/reachability better than a flat list. The observer is not itself a memory manager.
- **Distributed computing:** once dependencies are understood, independent runnable work might be sharded across Yoga/Ryzen Sage instances and reconciled with provenance, in a MapReduce-like arrangement.
- **Socrates / Diogenes:** interactive causal debugging and adversarial falsification of learned transitions.

These are hypotheses, not proof or requirements. No task graph in this phase. Shriek remains an uncommitted Lisp/IR idea for internal neural execution tooling; not on the roadmap, not exposed to models.

Relevant prior art: EBNF / Wirth-style grammar notation, finite automata, JVM profiling and generational GC, Unix provenance, and [LLGuidance](https://github.com/microsoft/llguidance) for incremental constrained decoding. Unlike token grammar enforcement, our observer consumes execution events and does not constrain generation. Earlier architectural analogies (Mondrian, Pollock, MapReduce) are inspiration, not evidence.

## 7. Deliverables and operating constraints

- Small observer implementation and grammar file(s), integrated with existing Sage event/replay interfaces.
- Unit tests, one replay/trace integration test and measured disabled/enabled overhead.
- Versioned transition trace schema and a small sample trace.
- Preregistered fresh benchmark plan, results when run, quantitative negative findings, and transition maps if justified.
- Updated profiler report with decisions, known/unknown claims, commits, exact commands, costs and reproducibility notes.

Use Bonsai first. Preserve locked baseline configurations and benchmark fixtures, sealed test isolation, existing tool semantics, and privacy (no machine addresses, secrets or private paths in published artifacts). Use Yoga/Ryzen only as available; do not touch Quentin's trashcan. No frontier model assistance during measured Bonsai work. Keep compute cheap with replay and pilot runs; do not expand cross-model work until the single-model target is established. Stop and report before any major implementation or compute expansion not covered here.

**Success for this phase:** we can read and replay task execution as a grammar, identify where transitions do or do not emerge, and make a better evidence-based choice after the next data batch. It is not necessary to demonstrate steering or improved benchmark scores in this phase.

First master the list. Then earn the parentheses.
