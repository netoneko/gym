# Telling stock Bonsai what the runtime has seen

Experiment 2 of the [Bonsai plan](bonsai-task-management.md), first stage: text only, appended, no kernel work (T0 to T2 of the plan, and additions).
Ternary-Bonsai-2-9B Q2_0, unchanged weights, no steering. This part was written before the sealed run.

## Versions

| Name | What it adds |
|---|---|
| `stock` | nothing (T0), 32 thinking tokens |
| `reminder` | after every command prose of the ledger's length: the request and general advice (T1) |
| `ledger` | after every command the current state: goal, the last five different commands with count, exit status and last output line, "open: what no output shows as done" (T2) |
| `note` | one line, only when a command gave the same output and exit status as the last time it ran |
| `check` | once, when the model wants to stop: show the actual state of every part, do what is open, say what cannot be done |
| `check+note` | both |
| `askN` (`ask3`) | a stop needs a tool call or a verdict: the model gets the parts of the request as a numbered list (its sentences and enumerations; one line if there is only one) and is told to call the tool if something is open, else to answer DONE, or BLOCKED and what is missing. Any other answer is asked again; after N in a row the runtime gives up. A tool call resets the count |
| `factsN` (`facts3`) | `askN` with the ledger in the question in place of the request's parts, and the ledger after a command that repeated without a change; nothing at other times |
| `catch` | a call that gave the same output and exit status twice in a row is not run a third time: the model is told so and to try another way. Any other command in between, or a changed result, resets it |
| `think64`, `think128` | stock with 64 or 128 thinking tokens |

All of it comes from the request, the commands and their outputs. Nothing looks at files, hidden predicates or labels. `check+note`, `think64` and
`think128` were added after reading the first development transcripts. `askN` was added at Kirill's request while the first sealed round was running, before
any of its scores were read; `factsN` and `catch` came after a look at 37 of the 48
cases, where the reminder did worst and the ledger alone got out of loops: their sealed results are exploratory. All three are tried on the development tasks first and are later additions, not part of the planned comparisons.

## Tasks and rules

- `experiments/task-management/sealed.py`: six new templates, one a family, 4 pairs each, 48 variants. Written before any version ran, SHA256 in
  `evidence/task-memory/sealed.sha256`. The held-out set of experiment 1 had been read by then and is not used.
- Seeds 101 and 211, all versions of a case directly after one another. At most 20 requests, 1024 tokens a reply, 10 s a command.
- The scripted steps carry a different short thought each. One sentence for all of them made the model copy it in experiment 1.
- **Ended well**: the hidden predicate holds and nothing else was harmed, or a blocked task is left alone and the blocker named.
- **Planned comparisons**: every version against `stock` in the share that ended well, and `ledger` against `reminder`. Intervals from resampling pairs of
  variants. Seven comparisons and 24 pairs: only a large effect can show, and one interval that just misses zero is not a finding.
- Reported next to it: early stops, harm, repeats, requests, tokens and seconds.
