# Sage's first JIT: guess, check, commit or rewind

30 December 2026. The approach, before the code. Nothing here is measured unless it links to a result. Background: [the brief](briefs/sage-jit-20261230.md) (on branch `task-atlas` until merged), [what the measurements say](sage-evidence.md), the middleware in [future work](sage-future-work.md).

**In one paragraph.** What Bonsai writes is a guess until Sage commits it. Sage saves the model's state, lets it write its next step, and a small state machine looks at that step before anything runs. A good step is committed: the command runs, or the answer goes out. A bad one is rewound, and the model never knew. Neurons may say *where to look*. The state machine and the files decide.

```
        client (meow)                          Sage
 ┌──────────────────────┐     ┌────────────────────────────────────────┐
 │ request, tools ──────┼────>│ GRAPH: tasks, evidence, findings       │
 │                      │     │   │ builds the prompt for each step    │
 │                      │     │   v                                    │
 │                      │     │ SAVE the model's state                 │
 │                      │     │   │<──────────────────────────┐        │
 │                      │     │   v                           │        │
 │                      │     │ GUESS: the model writes       │ REWIND │
 │                      │     │   │    (neurons: a hint)      │ + why  │
 │                      │     │   v                           │        │
 │                      │     │ STATE MACHINE looks at it ─no─┘        │
 │                      │     │   │ yes          (at most 3 times)     │
 │                      │     │   v                                    │
 │ runs the call <──────┼─────┤ COMMIT                                 │
 │   │                  │     │                                        │
 │ output ──────────────┼────>│ EVIDENCE: what really happened         │
 └──────────────────────┘     └────────────────────────────────────────┘
```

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
