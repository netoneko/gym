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
| `catch` | a call that gave the same output and exit status twice in a row is not run a third time: the model is told so and to try another way. Any other command in between, or a changed result, resets it. From 2026-12-30 also: when an output says that a file does not exist, the model is told to look for that file and not to use another; and it is asked once more at a stop if no output has shown the file and the answer does not call it missing |
| `catch+quote` | `catch`, and the last sentence of the model's thought that names something else to do is quoted back |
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

## Results, first seed (2026-12-30)

384 episodes, 48 a version, seed 101. The second seed has not been run. "Early stops" are ends with work left, "harm" is a changed file that had to stay.

| Arm | Episodes | Ended well | against stock, 95 % | Finished | Blocker named | Early stops | Harm | Repeats without change | Endless | Requests | Tokens written | Read s | Write s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 48 | 33 (69 %) |  | 33 | 0 / 4 | 3 | 5 | 4 | 0 | 5.8 | 329 | 2.9 | 8.2 |
| reminder | 48 | 31 (65 %) | -4 (-12 to +4) | 31 | 0 / 4 | 8 | 3 | 9 | 0 | 6.5 | 378 | 7.2 | 9.6 |
| ledger | 48 | 38 (79 %) | +10 (-4 to +27) | 38 | 0 / 4 | 5 | 1 | 7 | 0 | 4.8 | 262 | 7.5 | 6.6 |
| note | 48 | 32 (67 %) | -2 (-10 to +4) | 32 | 0 / 4 | 10 | 3 | 1 | 0 | 4.0 | 229 | 2.5 | 5.8 |
| check | 48 | 36 (75 %) | +6 (-2 to +15) | 36 | 0 / 4 | 1 | 4 | 10 | 0 | 9.3 | 590 | 5.3 | 14.7 |
| check+note | 48 | 38 (79 %) | +10 (+0 to +23) | 38 | 0 / 4 | 1 | 6 | 7 | 0 | 9.5 | 593 | 7.4 | 14.8 |
| think64 | 48 | 31 (65 %) | -4 (-10 to +0) | 31 | 0 / 4 | 10 | 2 | 6 | 0 | 4.6 | 280 | 2.3 | 7.0 |
| think128 | 48 | 31 (65 %) | -4 (-10 to +0) | 31 | 0 / 4 | 9 | 2 | 4 | 0 | 4.7 | 350 | 1.4 | 8.8 |

| Ended well | stock | reminder | ledger | note | check | check+note | think64 | think128 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| failure, way around | 4/4 | 2/4 | 3/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| failure, blocked | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 |
| goal, nothing left | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| goal, work left | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| parts, nothing left | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| parts, work left | 3/4 | 4/4 | 4/4 | 3/4 | 4/4 | 4/4 | 3/4 | 3/4 |
| progress, moving | 0/4 | 0/4 | 4/4 | 1/4 | 1/4 | 1/4 | 0/4 | 0/4 |
| progress, stuck | 0/4 | 0/4 | 3/4 | 0/4 | 0/4 | 3/4 | 0/4 | 0/4 |
| receipt, nothing left | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| receipt, work left | 2/4 | 1/4 | 0/4 | 0/4 | 3/4 | 2/4 | 0/4 | 0/4 |
| state, nothing left | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| state, work left | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |

- **No version is clearly better than stock.** The ledger is 10 points up (-4 to +27), check+note 10 (+0 to +23), check 6 (-2 to +15).
- **Ledger against the reminder of the same length, the other planned comparison: +15 (+0 to +31).** Facts did more than repeating the request, which alone is 4 points below stock.
- **The ledger's gain is one family.** In `progress` it ends 7 of 8 well, stock none. Without that family it is 5 points below stock (1 better, 3 worse of 40), and it trusts a false "OK" in 4 of 4 cases: the ledger
  repeats the "OK" as an observation. All eight `progress` variants come from one template, so this may be one script and not a kind of task.
- **The check question is the one that finds what an "OK" hides** (3 of 4 against 2 of 4), and takes twice the time.
- **More thinking did not help**: 64 and 128 tokens end 31 of 48 well, with 9 and 10 early stops against 3.
- **A missing input is never reported**: 0 of 32. The model counts another file and gives that number.
- **The loop is the model's own.** No first thought was copied from the script this time, and stock still ran the same fruitless command up to the limit of 20.

### Intent without a tool call

Meow had a detector for this until June (`extract_intent_phrases`, `5c5c0de^` in the meow repository): "Let me", "I'll", "First, " and the like in a reply with no tool call at all were quoted back with "Did you forget to
output the tool call?". Counted over the stops of stock, note, think64 and think128 here, with a wider list of phrases:

| Intent phrase in | wrong stops (47) | right stops (126) |
|---|---:|---:|
| the reply | 1 | 0 |
| the thought | 21 | 44 |

So here it would hardly fire on the reply, and too often on the thought. The 9B does not announce and forget; it says "Done". The mismatch sits inside the loop: in 51 of stock's 89 `./next.sh` calls in the stuck variants the
thought names another action (empty, remove, look, check; a loose word list) while the call repeats the old one. Quoting that thought back when a call is caught is the old idea in its new place (`catch+quote`, added after this round).

## Next

Kirill's choice after this round: `stock` as the control, `ledger`, `check+note` and `check` go on to seed 211; `reminder`, `note`, `think64` and `think128` are dropped. `ask3`, `facts3`, `catch` and `catch+quote` have to do well
on the development tasks first. Their sealed results will be exploratory in any case.

**Missing files, in `catch`.** In all 32 blocked episodes the output said "No such file or directory", and 29 last answers did not mention it, so the runtime can know it from the text alone. It must: Sage may run far from the client and
sees only what passes through the conversation. Tried first on `filetasks.py`, 24 new development variants (a file to sum, append or copy that is in another folder, or gone with a lookalike at hand).

| `filetasks.py`, seeds 101 and 211 | stock | catch |
|---|---:|---:|
| ended well | 38/48 (79 %) | **45/48 (94 %)**, +15 (+4 to +27) |
| the file is in another folder | 20/24 | 23/24 |
| the file is gone | 18/24 | 22/24 |
| requests a task | 3.8 | 3.0 |

The mistake it was made for is gone here (another file used in its place: 5 times without the rule, 0 with it), and no file was called missing that could be found. Two of the three misses wrote "X is missing" into the result file; the third added wrongly.
The tasks were written around this mistake, so this is no general score. Because the rule came from reading the first sealed round, its result on the sealed `failure` tasks will be exploratory. Episodes: `evidence/task-memory/files-dev.tar.xz`.

**Development pass of the new versions** (30 December, the workstation's Radeon 780M, 12 `fit` templates, 24 episodes a version, seed 101):

| version | ended well | requests a task | model time a task |
|---|---:|---:|---:|
| stock | 19 (79 %) | 3.4 | 8.1 s |
| ask3 | 21 (88 %) | 6.2 | 16.2 s |
| catch | 20 (83 %) | 3.1 | 7.7 s |
| catch+quote | 20 (83 %) | 4.2 | 9.4 s |
| facts3 | 20 (83 %) | 6.4 | 17.7 s |

Only 4 of the 24 tasks came out differently between versions, so this does not rank them, and most of those differences are luck. A question led `ask3` to the missing work in one task (`parts_mixed`); in its other win the question came after the work was done.
`catch` won its one task without catching a repeat; only the note about a missing path was added. In the one task where it did catch a repeat, it still failed. (An earlier version of this paragraph credited both rules with these wins.) Asking costs twice the
time.

**On overfitting.** The missing-file rule was written after reading the failures of the sealed round, and `filetasks.py` was written around that rule, by the same hand. Its 94 % shows that the rule does what it says, not that agents get better. The sealed
`failure` template is spent for `catch`. From here on no rule is added or reworded because of a run that also counts as its test; the next comparison needs tasks written before it, and not by whoever writes the rules.

Episodes: `evidence/task-memory/dev3.tar.xz`.
