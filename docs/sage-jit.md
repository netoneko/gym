# Sage's first JIT: guess, check, commit or rewind

30 December 2026. The approach, before the code. Nothing here is measured unless it links to a result. Background: [the brief](briefs/sage-jit-20261230.md) (on branch `task-atlas` until merged), [what the measurements say](sage-evidence.md), the middleware in [future work](sage-future-work.md).

**In one paragraph.** What Bonsai writes is a guess until Sage commits it. Sage saves the model's state, lets it write its next step, and a small state machine looks at that step before anything runs. A good step is committed: the command runs, or the answer goes out. A bad one is rewound, and the model never knew. Neurons may say *where to look*. The state machine and the files decide.

```
┌─ CLIENT (meow)            [x] built ───────────────────────────────┐
│ sends the request, the tool list and each command's output         │
└────────────────────────────────────────────────────────────────────┘
               │ 
               v
┌─ GRAPH                    [ ] missing ─────────────────────────────┐
│ T tasks      what was asked, open or done                          │
│ E evidence   what really ran, and for which version of files       │
│ F findings   believed only once a prediction came true             │
│ builds a fresh prompt for every step, plus the source in work      │
└────────────────────────────────────────────────────────────────────┘
               │ 
               v
┌─ SPECTER                  [x] one rule, not yet tried on Bonsai ───┐
│ runs the loop below and connects all the parts                     │
│                                                                    │
│   1 SAVE     keep the model's state           [x] in Sage          │
│       │<───────────────────────────────┐                           │
│       v                                │                           │
│   2 GUESS    write the next step       │      [x] sampling         │
│       │      nothing runs yet          │                           │
│       ├··> NEURONS: "about to stop"    │      [x] probe [ ] map    │
│       v      only a hint               │                           │
│   3 JUDGE    the state machine ──bad───┤      [x] sage-machine     │
│       │      repeat? done, no proof?   │                           │
│       │      tasks open?               │                           │
│       │ good           4 REWIND + why ─┘      [x] in Sage          │
│       │                (3 times at most)                           │
│       v                                                            │
│   5 COMMIT   now it is real                   [x] built            │
└────────────────────────────────────────────────────────────────────┘
               │ the client runs the command
               v
┌─ EVIDENCE                 [~] rules built, storage missing ────────┐
│ the real output, and which files changed                           │
│ as predicted?  the finding is confirmed, the guess was free        │
│ different?     rewind to before the prediction                     │
└────────────────────────────────────────────────────────────────────┘
               │
               └──────> back to GRAPH, next step

┌─ TEST BENCH, beside it all ────────────────────────────────────────┐
│ level 1  random garbage                       [x] 20,000 runs      │
│ shadow   recorded runs, only watching         [x] 126 runs         │
│ level 2  a table that acts like Bonsai        [ ] next             │
│ level 3  Bonsai itself, new jobs              [ ] decides          │
└────────────────────────────────────────────────────────────────────┘

[x] built   [~] partly   [ ] missing
```

State of 30 December 2026, evening. **Specter** is what turns the parts into a runtime. The name is for Spectre, the speculation that leaves traces, and for Max Stirner's spooks: ideas that ask to be obeyed without being real. What the model writes is one until it is committed. See "Specter runs" below.

## Rules of the design

1. **A command is words until it is committed.** `rm` can be guessed and thrown away. Commit is the only door to the world.
2. **Observation and claim are kept apart.** Evidence (`E`) is written by Sage from what ran. Findings (`F`) and "done" are the model's claims until evidence carries them.
3. **Predict before looking.** To test a finding, the model first writes what the command will print if it is true, and if it is not. Sage compares. If both predictions are the same, the test settles nothing. A correct prediction is also a correct speculation: one mechanism for both.
4. **Evidence expires.** Each line remembers the state of the files it saw. A later change makes it old, as in `make`.
5. **The prompt is an output.** It is built from the graph for each step: open tasks, their evidence, and the exact piece of source being worked on. At 4k the list that lacked the source sent the model back to the same file after 30 of 41 compactions ([partial Oof](oof-partial.md)).
6. **Every interference has a limit,** and after it the model's reply goes through as it is. Simple requests take a short way past all of this.
7. **A neuron never decides.** It goes with what the model believes, right or wrong ([recheck](signal-recheck.md)). Used as a trigger it may be jumpy, since a false alarm costs one cheap check.

## The first path: before "Done!"

18 of 26 failed jobs in the first two atlas rounds ended with a claim of success. So: when the model wants to stop, the machine compares what was asked with what changed, once, and puts a gap back to the model. It needs no neuron; the trigger is the stop itself. A neuron that tells right from wrong stops, if there is one, can later say when the check is worth its time.
The blind spot: the machine can only check what it knows was asked. The model made a list in 4 of 27 jobs that needed one, so writing down the parts of the request has to be a state of its own, before the work.

## Three levels of trying it

| Level | Who plays the model | What it can show | Cost |
|---|---|---|---|
| 1 | random garbage | the machine never hangs, never loops, never commits a claim as a fact | seconds |
| 2 | a table of Bonsai's habits from recorded turns; a small network only if the table is too poor | which rules help, how often they fire for nothing | seconds |
| 3 | Bonsai | whether it is true | ryzen, half an hour for 36 jobs |

Level 2 may rule ideas out and choose two or three. **Only level 3 decides**, because the table has never seen Bonsai answer to an interference. What level 3 shows goes back into the table. The table is fitted on some runs and checked on others before anybody believes it. Akuma's `akuma-scheduler` crate works the same way.

## Speculation, later

- **Several guesses** from one saved state, the first that passes is committed.
- **Past a command:** run it if it only reads, or let the model predict its output, go on, and rewind when the real output differs.
- **Cost.** A saved state is about 50 MB in the server's log at 820 tokens, since the recurrent layers cannot be cut back. Worth it only if `p * saved - (1 - p) * rewind - checking > 0`, each term measured.
- The states belong in graphics memory. The machine stays in Rust on the processor: a token takes about 40 ms on ryzen, a decision takes almost nothing, and both see the same memory.

## Kept out for now

Steering, embeddings instead of text, several workers. One path, one guard, new jobs for the last test.

## First code: `sage/sage-machine`

Pure Rust, no dependencies, no model. `judge(step)` says commit or rewind with a reason, `observe(outcome)` takes in what really happened. Five rules, each can be switched off: a list first, no repeat while nothing changed, no "done" before something ran, no stop with open tasks, one review before a stop.

**Level 1 found a bug in the design at once:** the first version forbade running a script again for the next item in a queue. A command that changed something may now be repeated. After that 20,000 random runs keep within the limits, and no "done" without a run is ever recorded as done.

**Shadow mode:** 126 recorded runs went past the machine, which only said what it would have held. These are the runs the rules were thought up on, so this shows how often they fire, not that they help.

| Rule | Held | Where the run got nothing new, or was not right |
|---|---:|---:|
| Repeat, 54 errands | 295 of 1,592 calls | 295 |
| Repeat, 72 small jobs | 3 of 282 calls | 3 |
| "Done" before anything ran | 4 | 4, all in runs that failed |
| Stop with open tasks | 2 | 2 |
| Review before a stop | 62 | 13; the other 49 stops were right |
| List first | 50 runs | (2 of the held calls) |

- **Holding repeats is safe here and worth it on long runs:** one errand call in five, and none of them would have shown a new line. The errand logs do not record file changes, so new output stood in for them.
- **The review fires on every stop with work behind it**, and four of five are needless. That is the place for a neuron: to say which stops deserve it.

`experiments/machine/events.py` turns recorded runs into input for `shadow`. Next: the table of habits (level 2), then Bonsai itself on new jobs.

## Specter runs: `sage/sage-specter`

    specter -XX:+ReviewStops -XX:+PrintSpeculation -Xss12288 model.gguf

A server for `/v1/chat/completions` on this machine, one request at a time, no streaming. Its switches and its log follow the old HotSpot, on purpose:

       21.350     6 %    specter::stop (29 tokens)   made not entrant: Review
       21.350     6      specter::stop (129 tokens)   committed in 5.4 s, 326 known

- **Format:** the prompts of 607 recorded turns come out identical to llama-server's, and all 607 replies read back the same.
- **One rule:** the first stop after work is taken back once. The second try begins with a given first sentence of the model's own thought ("Before I answer, I go through the request part by part and check what my commands really changed."). The client sees that thought, and finding it in the conversation later tells Specter that the review is done. So it keeps nothing between requests.
- **Requests without work before them** make no save for a review and cannot be held.
- Guesses that were taken back are in the reply's extra field `specter`.

Tried so far only on the 0.8B Qwen on the processor, with made-up command output (`experiments/specter/ask.py`): it held three stops of three, once each. **The review changed no outcome there:** the job was already finished, and the small model did not look again, it only repeated its answer. Whether the sentence makes Bonsai look is the question for level 3.

### Bonsai, 20 new jobs, three rounds each (30 December 2026)

The measures were fixed in `experiments/specter/run.py` before the runs. Both arms come from one run: the files at the first held stop, and at the end.

| | |
|---|---:|
| Right without the review | 38 of 60 |
| Right with the review | **38 of 60** |
| Wrong stops held | 8: saved **0**, looked again 2 |
| Right stops held | 37: spoiled **0**, looked again 9 |
| Time from the held turn on | 632 of 3,601 s |
| Ended without an answer after 15 turns | 15, 14 of them wrong |

**The review sentence does not help.** In 45 reviews it never changed a file. It costs time and brings nothing, so `ReviewStops` should stay off outside experiments. The machinery works: every held stop was reviewed once and went on.
This is about one sentence at one moment. Whether the model can be reached another way is open: [activation-paths](activation-paths.md).
Conversations: `evidence/specter/review-new-jobs.tar.xz`. The 20 jobs have now been looked at and are no longer new.

### Two other checks, on the known jobs (30 December 2026)

`experiments/specter/checks.py`: 27 old atlas jobs, two rounds, stock server on the yoga, no Specter. At the first stop the box was copied, and each check went on from the same state as a message from the user. The jobs were known, so this could only choose a check for a later test, not prove one.

| | "Check every part with commands" | The facts: what really changed, next to the request |
|---|---:|---:|
| Wrong stops | 16 | 16 |
| looked again | 16 | 11 |
| changed files | 3 | 2 |
| **saved** | **1** | **1** |
| Right stops | 38 | 38 |
| **spoiled** | **0** | **1** (`multi-1`) |

- **Neither is worth building in.** Right without a check: 38 of 54. With the first 39, with the facts 38.
- **Both saved the same run** (`false_success-1`, round 12). There Bonsai had already written that a file was missing, and stopped anyway. In the other 15 its answer was not corrected. One case, so an observation and no rule.
- Some of the wrong stops are arguable: "archive" as copy or move, `booklet.txt` for `booklet`.
- Conversations: `evidence/specter/two-checks-known-jobs.tar.xz`.
