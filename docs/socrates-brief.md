# Socrates: the Sage neural debugger

**Implementation handoff for Opus — 30 December 2026**

Socrates is to Sage what jdb was to the JVM. A small interactive tool for inspecting, replaying and intervening in neural execution. It is a research debugger, not an agent harness, a new inference backend, a compiler, or an automated steering policy.

The order is **collect data → inspect → intervene interactively → reproduce → validate → specialize in Specter**. Do not try to build HotSpot before we have the debugger.

## 1. Starting point

Read current Gym main and the `profiler` branch before editing. At briefing time, main was `5ed3e3b8` and profiler was `f0509b61`. Relevant documents:

- [Profiler status](https://github.com/netoneko/gym/blob/f0509b618fb1bf1fd2bde5cc86b0f2541aefb964/docs/profiler.md)
- [Existing implementation brief](https://github.com/netoneko/gym/blob/f0509b618fb1bf1fd2bde5cc86b0f2541aefb964/docs/profiler-brief.md)
- [Specter design](https://github.com/netoneko/gym/blob/main/docs/sage-jit.md)
- [Activation paths](https://github.com/netoneko/gym/blob/main/docs/activation-paths.md)

The expanded `sage-profile` can discover 2,678 named tensors, tap multiple tensor types across all 32 blocks, record selected token positions or dense sequences, and watch individual activation coordinates. The first six-turn comparison on Ryzen matched 390/390 top next-token IDs and their scores; that is not proof of identical full distributions. The ordinary attention output and recurrent memory-head output are accessible; full recurrent memory state capture is not yet implemented. Do not confuse memory-head output with the recurrent state itself.

Important discovery: the earlier eight-layer neuron map sampled only the eight ordinary attention blocks (3, 7, …, 31). The other 24 recurrent memory blocks had not been examined. Include them in the new atlas.

Measured on Radeon 780M:

| Mode | Tokens/s |
|---|---:|
| Off | 28.4 |
| Three watched neurons | 25.3 |
| All-layer residual + gated FFN | 19.6 |
| Plus heads and attention residual | 14.5 |

Even three watched neurons have overhead. Do not assume the cause is established; synchronization/readback is a hypothesis. The debugger can tolerate overhead, but future per-token production intents should avoid CPU round trips.

## 2. Finish the profiling experiment first

Continue the frozen 144-case in-memory intent suite in `experiments/intent`. It covers 20 matched six-operation families and 24 mixed cases, with development/held-out separation and renamed tools. There is no Bash, filesystem manipulation, network, or compaction in the workload. The tested operations are create, update, complete and list tasks, WRITE as a tool-control, and ordinary RETURN.

Collect natural execution first, then teacher-forced paths where useful. Keep successful and missed invocations separate. Probe all layers, early checkpoints as well as late syntactic ones, and retain exact token IDs and model/config provenance. Use matched WRITE controls, aliases, visible/logit baselines, random coordinates and structured shuffle controls. Do not treat forced tool syntax as spontaneous success or post-marker detection as prediction.

Produce the operation atlas and indexed, replayable path fixtures: exact input/output IDs, task state and receipt history, tensors/coordinates, time, and independent expected versus observed outcomes. Keep raw activations in Ryzen scratch, not Git. Retain manifests, checksums, code and compact examples. Preserve untouched holdout results for final evaluation; if already examined, create fresh cases rather than relabeling them as unseen.

The new atlas determines which coordinates or directions deserve interactive investigation. Do not hard-code a guessed TASK_NEW vector or assume the stop-neuron map transfers to task creation. Distinguish task semantics, generic tool invocation, tool spelling, execution phase, and correctness.

## 3. Minimal Socrates v0

Implement a command-line REPL, preferably a thin Rust binary over existing Sage session, capture, checkpoint and sampling APIs. Reuse the task fixture/store and existing replay machinery. Keep the core functions callable separately from the REPL so that another program can drive the same debugger later. Do not introduce an HTTP service, GUI, remote protocol, MCP server, assembler, or autonomous optimizer in v0.

The following names are suggested, not a rigid syntax spec. A single position selector should identify layer/tensor + coordinate, with shape checking. The REPL should be readable, support a help command, and emit machine-readable JSON on request.

| Command | Purpose |
|---|---|
| `load TRACE` | Open a recorded fixture and its initial state; verify model identity |
| `seek POINT` | Restore/replay to a named checkpoint or token offset |
| `inspect SELECTOR` | Read values, shape and optional existing readout |
| `set SELECTOR VALUE` | Override selected activation at its next applicable evaluation |
| `scale SELECTOR FACTOR` | Multiply selected activation at its next applicable evaluation |
| `patch SELECTOR TRACE POINT` | Copy compatible activation values from a matched path |
| `run [N]` | Generate a bounded suffix or stop at first complete action |
| `reset` | Clear active patches and restore the selected unmodified checkpoint |
| `compare` | Compare last branch with stock branch: output, action, task state, time |
| `show` | Display read-only annotated path / disassembly and current state |
| `quit` | Flush diagnostic journal and exit |

For convenience, zeroing is `set … 0`, and stepping is `run 1`. An intent name may expand to a validated selector later; initially use exact tensor addresses. Avoid a separate command for every possible operation.

Example (illustrative coordinates/values; no TASK_NEW signature established):

```text
socrates> load task-new/miss-0042
socrates> seek prompt_end
socrates> inspect layer23.ffn_swiglu[9261]
socrates> run
action: write
socrates> reset
socrates> set layer23.ffn_swiglu[9261] 0
socrates> run
action: <observed action>
socrates> compare
socrates> show
```

The debugger must explicitly distinguish where we are observing versus modifying. If a tensor for the current token has already been evaluated, a write must occur before consumption on a recomputed/next evaluation; never claim editing a host-side copied trace modifies the model. Define the timing of each intervention precisely. Default to one-shot, explicit scope; persistent interventions require an explicit bounded range and can always be cleared. Reject invalid coordinates, incompatible patches, nonfinite values, unbounded runs and unsupported tensors. Keep effects confined to experimental sessions and the in-memory tools.

### Replay model

- **Exact trace replay:** read stored event/token/activation sequences without inference; reproduce the annotated path and state machine decisions. This cannot show a counterfactual result.
- **Live branch replay:** reconstruct or restore the model and sampler immediately before the desired intervention, including all relevant recurrent state and KV state, and generate a fresh suffix. Reset/copy the task store for each branch. Recalculate receipts from observed actions; never reuse stale receipts on a diverging branch.
- Validate an unmodified replay against the original under the same model, seed, backend and sampler settings. If exact preservation of RNG/state is not supported, disclose it; use deterministic teacher forcing or explicitly reproducible reseeding and compare distributions rather than pretending exact replay.
- Token-level and named semantic checkpoints are sufficient for v0. Implement tensor mutation as a pre-consumption hook during the graph execution, not a pause/resume inside arbitrary GPU kernels. If a hook cannot safely support a tensor/backend, report it, and start with a supported FFN coordinate.

No external tool side effects in debug mode. This is a debugger for fixture execution, not a way to replay live user actions.

## 4. Journal and human-readable neural assembly

Automatically record every session and branch in a versioned append-only JSONL journal. Include:

- Trace/checkpoint identity, parent branch, model and backend hash/config, prompt and token IDs, sampling state/seed, original and branch-local task state.
- Intervention selector, original value, replacement value, scale, source trace if patched, token span and evaluation point, whether it was applied or refused.
- Observed tokens, action, arguments, receipts, final task-store predicates, timing and guard results.
- Stock comparison, replay parity, errors and termination reason.

A session must be reproducible as a scripted sequence of the same commands or journal records. Do not auto-grade unsupported claims through a language model; deterministic fixtures remain the oracle.

Generate an optional read-only, assembly-like listing for humans:

```text
.path task-new/0042
  0000  OBSERVE     prompt_end
  0001  PROBE       TASK_NEW       <measured score>
  0002  PATCH       layer23.ffn_swiglu[9261]
  0003  DECODE      <actual token count>
  0004  CALL        <observed tool and arguments>
  0005  RECEIVE     <actual receipt>
  0006  TRANSITION  <observed state change>
.end
```

Use measured values only; unknowns remain unknown. This is **disassembly for reading**, not a new instruction language to implement. Later, recurring paths may become guarded Specter passes and eventually hot-path GPU kernels.

## 5. Interactive method and future GLM integration

Our first research task is discovering a causal TASK_NEW signature. Use matched contexts with a correct task creation and a missed creation; start by comparing activation differences around the earliest discriminating point. Manually apply a bounded single-coordinate or matched-path patch, then compare with the unmodified branch. Inspect not just tool choice but valid task content and state. One changed output is a hypothesis, not proof; repeat seeds and compare random coordinates and control interventions later, on frozen cases.

Expose the debugger engine through a compact typed command/result interface so an external agent such as GLM can eventually call it. The identical API should serve human and automated investigations; no duplicative RPC layer now. A future GLM session can search traces, propose interventions, replay branches, and export candidate intent descriptions while operating under an explicit compute budget on development data. Neither GLM nor the debugger chooses its own ground-truth grade. Independent held-out validation remains separate.

Do not run an open-ended GLM search in v0. Use no external model dependency for ordinary Sage execution. GLM is a potential offline optimization engineer, not part of the deployed runtime.

## 6. Where this goes after the debugger works

```text
Gym workloads -> Sage profiler -> Socrates debugger
                    |                  |
                    +---- replayable --+
                          experiments
                               |
                   independent validation
                               |
                       Specter intent pass
                               |
                    GPU-resident hot path
```

A candidate intervention becomes an intent only after causal, bounded tests show an improvement in correct task creation without excessive false creations, duplicates or unrelated damage. Guards consult task state; actual action and args are validated prior to commit. Discarded guesses remain internal, recorded in our traces but not exposed as completed actions. No invisible external side effects.

CPU hosts the control plane, state machine and tool validation. The eventual hot per-token neural probe/steering path belongs on the GPU, ideally fused with an existing operation. A tiny CPU readout may be a useful reference implementation, but measure synchronization/copy costs before deploying it. Vulkan/SPIR-V on the current Radeon is a plausible future route, not a required v0 implementation; CUDA etc. later.

Bonsai is the only v0 target. LFM and Ministral may benefit from the same methodology later, but expect model-specific coordinates and shapes. An intent contract might transfer; its activation signature need not.

## 7. Deliverables and stop point

1. Finish and report existing frozen profiler workload; index replayable fixtures and atlas.
2. Implement minimal Socrates REPL and shared callable command engine, reusing Sage.
3. Demonstrate load, seek, inspect, one safe bounded intervention, reset, stock comparison and journal replay on a synthetic/development fixture. Validate capture-only and no-op parity; check rewind and task-store isolation. Test out-of-range and unsupported tensor handling.
4. Demonstrate read-only disassembly generated from a real recorded path, with provenance.
5. Commit code, tests, small reproducible journal example and a short usage document. Record actual unsupported capabilities and timings. Publish no host addresses or raw massive activation dumps.
6. Hand Socrates to Kirill for interactive work. Pause before systematic causal steering, automatic GLM optimization, or changing default Specter behavior. Agree on the candidate intent and frozen causal protocol first.

No need for generational compaction, evidence graph, elaborate assembly parser, full debugger wire protocol, GPU fusion or multi-model support in this step. Retain those as architectural context.

**Goal:** We should be able to see what Bonsai is doing, change a specific activation, replay the same decision under controlled conditions, and observe whether anything useful changes. Once we can do that reproducibly, Specter has something real to optimize.

Socrates guides; Specter specializes.
