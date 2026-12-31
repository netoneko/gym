# GymVM: binary tool receipts and bounded speculative branching

**Experiment brief for Claude — 31 December 2026**

## 1. Hypothesis

A better branching strategy does not eliminate exploration; it stabilizes it.

Instead of predicting arbitrary shell output, design a tool ABI with a predictable, bounded response distribution. Preserve the model's freedom to choose commands, inspect intermediate states, and explore alternative plans. At the execution boundary, however, a command that does not need to return data immediately can produce one of two known receipts: `OK` or `FAILED`.

GymVM can prepare continuations for those receipts while the actual tool runs. When its real status arrives, select the matching branch and discard the other. This is speculative **prefill**, not speculative execution of shell commands.

A successful exit status is not a correctness proof. The benchmark judge remains independent.

## 2. Why now

Socrates already supports replay, token-level seeking, seed-controlled alternate continuations, kept model states and a Python research wrapper.

At main commit [1ea671043b](https://github.com/netoneko/gym/commit/1ea671043b), the completed Ryzen reuse benchmark reports a 46.6% reduction in total Socrates time with aligned reuse (16 journals), and rewind time fell from 541 s to 58 s. All 512 checked rows for each reuse strategy matched the baseline model-state hashes on Ryzen. The Akuma/HIP results are promising but incomplete (13/16 journals, 52.9% reduction). The Ryzen state cache used up to 1 GiB; a 256 MiB limit lost much of the gain. These figures establish a useful starting point, not proof that tool-response speculation will be profitable.

Sources: [reuse results](https://github.com/netoneko/gym/blob/main/docs/reuse-preliminary.md), [Socrates lab wrapper](https://github.com/netoneko/gym/blob/main/experiments/dogfood/lab.py).

## 3. Tool contract

Conceptually:

```bash
if ( <command> ) >> "${log_file}" 2>&1; then
    printf 'OK\n'
else
    printf 'FAILED\n'
fi
```

Implement this at the tool adapter rather than requiring the model to emit that wrapper. Preserve the existing shell semantics and record the actual exit code, stdout and stderr in per-invocation logs; the snippet is illustrative, not a complete implementation.

- Give commands a unique log location scoped to the job and invocation. Do not append unrelated calls to one shared log.
- Let the model request output explicitly via an observation operation. Observation commands return ordinary data, not another receipt. An explicit execution/observation mode is preferable to guessing intent from arbitrary shell syntax.
- Explain the receipt and log-reading convention succinctly in the experimental tool schema.
- The exact model-visible serialized response, including tool markers, must be known before the tool returns. Any call identifier in it must already be known. Do not include nondeterministic timestamps, output lengths, or variable error text in the predictable receipt.
- Timeouts, invalid commands, cancellation and infrastructure errors need explicit handling. Either map them consistently to the failure class with details available in the log, or treat them as out-of-ABI events and fall back to normal prefill. Never validate a predicted receipt that differs from the actual one.
- Commands run only once in the real sandbox. The losing speculative branch must never execute a tool or mutate the filesystem.
- Keep logs outside benchmark input/output files; preserve input integrity, and bound log growth. Do not expose judge answers or hidden tests.

## 4. Runtime strategy

1. Decode a real execution-mode tool call.
2. Freeze or fork its pre-response model state and launch the command asynchronously.
3. While the command is in flight, prefill the exact serialized `OK` and `FAILED` responses from that common state, as scheduling and memory permit.
4. The real tool status selects the matching state. If it is not ready, finish it or fall back; do not wait for the losing branch.
5. Release the losing state. Resume actual generation only from the validated branch.
6. Explicit log observations use the ordinary tool path and are not binary-prefill candidates.

Start with prefill only. Do not speculate additional generated tool calls, run parallel shell alternatives, modify model weights, or introduce Shriek/GLM into the first pilot.

Ryzen has a single relevant inference execution path unless the current implementation demonstrates otherwise. Two branches may be processed sequentially, not concurrently. Prioritize the more likely receipt using an explicitly stated policy (initially OK-first); cancel useless work promptly. Include actual synchronization, copying, KV allocation/restore and scheduling overhead. No hypothetical parallel speedup should be counted as a measured gain.

## 5. Ryzen pilot

Freeze the model, quantization, backend (Ryzen/Vulkan), build, sampling parameters, task list, seeds, timeouts, cache policy and judge. Use the existing shell-chain cohorts, including ordinary successes, difficult chains and commands with failures where available. Pick six jobs before collecting outcome data.

| Arm | Tool ABI | Speculative prefill |
|---|---|---|
| A — stock | Existing Bash output | Off |
| B — receipts | Binary execution receipts; explicit observations | Off |
| C — speculative | Identical to B | On; two candidate receipts |

Six jobs × four predeclared seeds × three arms = **72 planned runs**. This is a pilot, not a powered confirmatory experiment. Randomize or interleave arm order within job/seed blocks; keep machine load and temperature comparable. Use the same 1 GiB retained-state limit where applicable. Do not silently substitute a different backend or build for one arm.

A vs B tests effects of the ABI on reasoning quality, actions and overhead. B vs C isolates the runtime optimization. A vs C tests end-to-end net benefit. Because A has different model-visible output, exact trace equivalence with B is not expected.

Before the 72 runs, perform a small deterministic smoke test for success, nonzero status, output retrieval, command side effects, log isolation, an immediate return, and a deliberately delayed command. Verify C against B on the same machine/build/seed: identical actual receipts, generated token IDs and state hashes at corresponding checkpoints (where supported), and final filesystem results. A mismatch invalidates the speculative implementation until explained. The synthetic delay is a functionality/upper-bound check, not representative workload evidence.

If B vs C reveals negligible overlap on ordinary commands, preserve that negative result. No need to run the whole expensive matrix if the mechanism is broken; document any early stop and changes, freeze a new plan before restarting.

## 6. Measurements

Per invocation and run, emit machine-readable receipts/traces to a separate evidence directory (JSONL; compress raw traces afterward), with a concise Markdown summary:

- Correctness: complete job success, parts right, input integrity, malformed commands, timeouts.
- End-to-end wall time and time in inference, tools, logs, snapshot/restore, and speculative work; measure intervals using monotonic timestamps rather than summing overlapping categories.
- Count execution calls, observation calls, extra log reads, bytes returned and decode/prefill tokens.
- Actual receipt frequencies; eligible calls; completed, partially prepared, discarded and fallback branches.
- Prefill tokens in candidate branches, validated prefetched tokens, discarded tokens; report retained fraction = validated speculative tokens / all speculative tokens actually computed. Report zero-denominator as N/A.
- Actual tool duration, time to readiness of selected candidate, and residual prefill latency after tool completion.
- Peak host/GPU memory, retained cache size, state copying and eviction costs; total validated speculative work per peak retained GiB can be reported alongside latency, not as a replacement for it.

Use job/seed paired comparisons; show individual outcomes, distributions and uncertainty, not just aggregate percentages. Preserve failures and logs. For this pilot prioritize effect direction and practical magnitude, not significance claims.

A useful latency model for one call is:

```
T_stock = T_tool + T_prefill(actual)
T_spec  = T_tool + T_residual(actual) + T_validation_and_commit
```

This assumes the tool duration is unchanged and all candidate work before completion is overlapped. If contention extends tool time or adds other overhead, include that in measured wall time. With a single inference path, wasted computation can still be expensive even when hidden behind tool latency. Short shell commands may leave almost no opportunity to prefill; variable length observation responses remain outside this optimization. Extra log reads may cost more than the receipts save.

## 7. Related but separate Socrates experiment

The current chain-9 trial sampled 16 continuations from turn 15, token 48 and got zero correct repairs. Many variants inspected the file first and still constructed incorrect commands. The failure may have been committed earlier than that breakpoint; this is a hypothesis, not a demonstrated mechanism.

Use the existing lab.py interface for an independent counterfactual-debugging study:

1. Identify an observable incorrect operation or subdecision in a recorded failed trace.
2. Rewind to immediately before the suspected commitment token, then test nearby earlier points.
3. At each point sample the same prespecified set of seeds without any forced words.
4. Compare correction rate versus rewind distance, command semantics and candidate-token probabilities/activations where available. Distinguish intended transformation, decomposition, and actual command construction.
5. Judge both the repair and eventual task completion separately. Do not treat inspection alone as a failed repair if it can continue to an operation. Make sure the judge observes all relevant intermediate writes and cannot be fooled by an already-correct state.
6. If testing a forced nudge later, use the same-point, same-seed unforced control and report it separately.

[First lab tries](https://github.com/netoneko/gym/blob/main/evidence/lab/chain-9-first.txt), [alongside exploration](https://github.com/netoneko/gym/blob/main/docs/alongside.md).

This study addresses where recovery is possible in a neural execution trace. It is not part of the binary-receipt performance pilot, which must leave semantic exploration alone.

## 8. Deliverables

- Minimal, opt-in tool ABI adapter and speculative prefill implementation, with existing default behavior intact.
- Frozen pilot plan, machine/build details, smoke tests, raw run records and summary in Gym's established experiment/evidence layout.
- An honest go/no-go recommendation: correctness preserved? Does two-outcome prefill actually overlap useful work? Is the net wall-clock gain worth the cache budget and additional log reads?

If the answer is no, report why. If promising, consider measured scheduling alternatives (single likely branch vs two branches, cache-size sensitivity, and tool-duration thresholding) in a separately frozen follow-up. No need to invent a new language or execution engine yet.
