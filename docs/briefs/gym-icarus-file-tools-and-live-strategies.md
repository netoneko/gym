# Gym / Icarus: guarded file editing and live strategy switching

**2027-01-01 — handoff for Claude; implementation and exploration, not a new inference architecture.**

## Motivation

The Vibe pilot at Gym main `1d7af35` is not worth extending for now. Keep Bonsai and Meow. Retain the useful idea from Vibe: an exact edit with a checked precondition refuses invented old text and provides targeted feedback. A tool can prevent an invalid transition without a neural classifier. Do not assume it proves the edit is semantically correct.

The existing recovery matrix (`docs/recovery-dev.md`) found a repair among the tested interventions for 24/31 failed steps; 17/31 were recoverable under a retrospective simple input-guard/failure-fact rule. Neither number establishes complete-task success. GLM previously tried debugging but could not reliably beat random choices. Give GLM concrete interventions and better feedback, then measure against equal-budget controls.

## 1. Meow — small, opt-in file tools

Canonical Meow is github.com/netoneko/meow.py; Gym has the experiment copy at `experiments/tbench/meow.py`. Keep them synchronized for the new revision. Keep frozen baselines unchanged and record the exact tool set.

Add two tools; keep `write_text(path,text)` for explicit creation/full replacement, and keep bash/python available. No Vibe dependency, Node, TypeScript, or mandatory planning tool.

| Tool | Contract |
|---|---|
| `read_file(path, offset?, limit?)` | Read UTF-8 text; zero-based line offset, bounded result, explicit next_offset / truncated flag, no modification. Refuse a missing, binary, inaccessible, or invalid path with a truthful receipt. Preserve exact whitespace and newline semantics. |
| `edit_file(path, old_text, new_text)` | Replace exactly one occurrence of old_text in an existing file. Refuse if old_text is empty, absent, or ambiguous. No regex, shell, implicit normalization, or guessed replacement. Never create or truncate on failed preconditions. |

Both should have small, explicit descriptions and argument schemas; opt in via `MEOW_TOOLS=bash+python+write+read+edit+tasks` (exact key names may follow existing conventions). No automatic fallback from failed edit to full overwrite. Use a temporary sibling and atomic replacement where supported; preserve necessary mode bits, check stale content at commit, and reject unsupported symlinks/path types rather than changing another file. Confinement is the existing disposable sandbox; do not claim the tools alone are a security boundary. Use only supported standard-library operations, and test on CPython and the intended Akuma/MicroPython environment separately. If full atomic behavior is not supported, refuse or explicitly scope the implementation rather than silently weakening the contract.

Receipts must be concise: old text absent / ambiguous / stale / edited, target path, match count, exit status, and bounded useful readback if appropriate. No entire command or input body echoed. A successful edit receipt is evidence of a file transition, not evidence of task completion.

Integrate with existing lifecycle / telemetry (`API.observe`, `Meow.run_tools`, `automaton.py`): a read is a look, an edit is a change only on success, and a refused edit is an error. Preserve all tool-call IDs. Don't misclassify new tools as Bash with an empty command. Do not speculate on write side effects. Keep `write_text` existing behavior in the baseline; protection of supplied files is a separately measured policy.

Tests: correct replacement, missing and multiple matches leave file byte-identical, empty old text, same-text no-op, literal tabs/CRLF/Unicode, invalid arguments, paginated read with continuation, missing/binary files, stale precondition, filesystem refusal/permissions, output limits, and no modification to protected inputs. Integrate tests in the existing Meow suite and run in what we actually deploy. Run existing six local errands as development smoke, stock vs new tools with same model/quantization/sampling/limits. Match machine and fixture. Do not rerun full Vibe.

## 2. Socrates — strategy changes must not silently rewind

Inspect `sage/sage-socrates/src/{command,engine}.rs` and `experiments/dogfood/lab.py`. **Current `choice T P` clears both the current branch and stock comparison.** `seed` similarly clears the branch. These commands are useful for starting alternate continuations from an existing recorded checkpoint; they are not live switching. Do not silently change their semantics.

Add an explicit command/API (proposed `choice_live T P`) for active-branch sampling changes. At a valid paused/turn boundary:
- Preserve actual generated token prefix, model KV/recurrent state, branch's RNG sequence, thought counters/limits, pending actions, task state, receipts and sandbox state. Update the active branch's `Rules.choice` only. The default for future fresh branches remains separate.
- Reject an invalid or ended branch, a pending tool call whose side effect is unknown, or unsupported values. Define greedy behavior explicitly (temperature changes alone don't affect greedy output); no silent reseed.
- Return previous/new strategy, token/turn boundary, branch ID and actual effect. Journal the switch so repeated command journals replay exactly. Do not let stock comparison silently inherit changed rules; label the comparator and its complete recipe.
- Test stock→stock as a no-op (same tokens/probabilities, no extra randomness), stock→wide→stock from the same prefix, switching with a breakpoint / after an actual tool receipt, rejection at invalid boundaries, and exact replay. Preserve old `choice` and `seed` behavior.

Other strategy changes may need a rewind or a new prefill, not merely temperature. Use the existing Shriek/Python wrapper rather than a new language or VM. Expose two different operations:

```text
switch(strategy, parameters)   # continuation from the same active state if supported
branch(checkpoint, strategy, seed) # explicit rollback of model AND sandbox
```

Use `experiments/recovery/registry.json` and `recover.py` as the definitions for RF stock retry, R1 shallow rewind, R2 earlier approach, R3 cold, R4 wide, R5 guarded write, R6 observed failure facts, R7 alternative algorithm and R0 restart. Do not redefine these interventions under the same names. R3/R4 as live variants are distinct from R3/R4 as rewind strategies. R6/R7 may require retokenizing a properly placed note; use a supported message/prompt boundary and actual receipt, not `force` to smuggle a solution into reasoning. If the engine cannot append one safely, make a new branch from a valid prefix and record a prefill cost. Tool-set changes likewise require new template/prefill and matching tool schema; do not reuse invalid cached states.

Expose actual tool calls and their arguments from Meow in Socrates replays. Extend the sandbox dispatcher to handle read_file/edit_file/write_text plus existing bash/python/tasks when those tools were offered. Keep the same implementation/receipt format in live and replay; do not translate exact file edits into shell snippets. Keep old bash-only recordings replayable. Scope the first implementation to a sandboxed local task; no external writes or irreversible side effects.

For branching, preserve/reconstruct the selected checkpoint's file tree, read history, task list and model prefix together. An abandoned branch cannot leak mutations or task completions. Revalidate prior obligations before accepting progress. Reuse existing receipt journal and checkpoint cache. Do not declare that rollback is supported for environments that cannot be restored.

## 3. GLM exploration seat

Extend the existing `experiments/dogfood/lab.py` / `hunt.py` Python interfaces. GLM gets an allowlisted, structured control surface; not shell access, grader answers, arbitrary source edits, or arbitrary network access.

Proposed operations (adapt to the current Socrates API):
- `observe()`: bounded transcript, active strategy, checkpoint/turn, recent tool errors, repeated receipts, context headroom, and actual filesystem changes.
- `strategies()`: list eligible registry entries, effects and prerequisites.
- `switch(strategy)`: live continuation only when compatible.
- `branch(checkpoint, strategy, seed)`: restore a sandbox/model checkpoint and run a bounded alternative.
- `run(max_tokens/max_turns)`, `stop()`, `diary(hypothesis, observation)`: all charged against shared task budget.

GLM may select where and how Bonsai tries, but must not provide the correct command, exact replacement text, expected output or grader-derived facts. If exploring teacher-assisted interventions later, separate that arm explicitly. No GLM access to hidden checks; use observable receipts and visible test results available to every policy. Preserve existing force restrictions, token counting and unchanged twins for activation/forced-word experiments. Do not require either in this phase.

Include the new strategy sequence and switching points in cache recipe keys; the existing lab key is case, turn, offset, seed, force, steps, machine and would otherwise conflate different strategies. Preserve model/engine/tokenizer/fixture/source hashes and exact request and receipt boundaries. Every strategy switch, refusal, restore, prefill, and discarded attempt contributes to cost. Bound GLM requests, words, time, attempts and total Bonsai inference; enforce caps in the wrapper, not only in instructions.

### First exploration

1. Smoke-test both new file tools against the existing sandbox.
2. Choose 6-10 existing development failures spanning unread-input writes, repeated calls, persistent wrong transformations, premature closure, and context/receipt loss. Keep sealed tests unopened. Use Diogenes to reject places where no work already passes.
3. Compare equal-budget stock retry, deterministic failure-specific rule (guard for unread input; observed failure facts otherwise), random eligible strategies and GLM-guided strategy switching. For a live-switch intervention compare an unchanged continuation from the same prefix and a matched rewind arm where feasible.
4. Give GLM at most eight attempts per failure and a preset weighted-token/time budget. Start modestly and retain all failures/refusals. Use the same allowed actions and available telemetry in controls. Report GLM latency and token cost separately as well as combined wall time.
5. Require both local step repair AND completed task / preservation of earlier verified work. Report them separately, including how often GLM selects each strategy, strategy transitions, false interventions, and actual verified progress per minute. A single repaired command is not a solved job.
6. Read the diaries and derive candidate deterministic proxy rules from observed successes and failures. Freeze any revised rules before collecting fresh confirmation jobs. Only after evidence that GLM's decisions beat the simple rule and random controls should we consider a learned recovery predictor.

## Deliverable

Versioned opt-in Meow tools with unit tests, live strategy switching with explicit semantics, a GLM exploration adapter and example journal, and a small measured pilot. No new Vibe work, JEPA training, Lisp dialect, or full scheduler. Keep implementations small and commit the code, source references, setup, frozen plan, raw sanitized receipts and result notes to the appropriate Meow/Gym repositories via the existing workflow.

Sources: Gym docs/vibe-partial.md, docs/recovery-dev.md, docs/trace.md, docs/socrates.md, experiments/recovery/registry.json, experiments/dogfood/lab.py, experiments/dogfood/hunt.py; Vibe upstream is Apache-2.0 if any actual implementation is reused (retain appropriate notices; prefer the independently implemented contract).
