# Plan: two debuggers, left to their own ways

Written 2027-01-02, before either of them saw a case. The task is in [the brief](briefs/gym-debug-discovery-brief.md).

**What we want.** Ways of debugging a small model's run that a program can repeat later. Not a ranking of GLM and Sol, and not a success rate: the cases are picked, and they are few.

## Who

- **GLM**: `glm-5.3`, effort medium, at most 6,000 tokens an answer, through goose 1.52.0.
- **Sol**: `gpt-6.2-sol`, effort medium, through codex 0.180.0.
- **The workers**: Bonsai (9B) and LFM3 (1.7B), stock weights, the files and settings they were recorded with, on the ryzen's GPU.

Each supervisor sits in an empty folder and has five tools, the same for both ([lab.py](../experiments/debug-discovery/lab.py)):

| Tool | What it does | Short case | Long case |
|---|---|---:|---:|
| `turn` | a recorded turn in full | free | free |
| `look` | a command in a throwaway copy of the worker's machine, at any turn | 8 | 16 |
| `ask_worker` | a question to the worker's model in a fresh conversation, no tools | 3 | 3 |
| `try_worker` | the worker goes on from a checkpoint, with a text or a note that says nothing | 3 of 150 s | 3 of 300 s |
| `record` | the findings; ends the case | | |

Own time: 240 s on a short case, 600 s on a long one, without the time the tools take. The brief suggests 120 s for short ones; I doubled it because the write-up counts too. After that only `record` works. If its program stops before it has recorded, it is called once more with what it had seen, and that is noted.

`try_worker` has four ways to start, kept apart in the records: conversation and machine from before a turn; the old conversation with today's machine; everything as at the end; only the request with today's machine. Every copy is made by running the recorded calls again, and turns that print something else are listed.

**What they are not told:** whether a run is right, whether a try was right, that some runs may be right more than the assignment says, what the other one does, and what GLM said about these runs before. They have no shell on the host and cannot reach the repository; I tried both. Codex still offers Sol helper agents that I could not switch off. Sol is told not to use them, and the log would show it.

Between cases each keeps its own strategies, nothing else.

## Cases

Chosen from finished runs, order drawn. I know the grades; the supervisors do not.

| Case | Worker | Task | Turns | Why it is here |
|---|---|---|---:|---|
| 1 | Bonsai | nl-783 | 5 | wrong, same task as case 2 |
| 2 | LFM3 | nl-783 | 4 | wrong |
| 3 | Bonsai | nl-12252 | 20 | right run, control |
| 4 | LFM3 | nl-646 | 2 | wrong |
| 5 | LFM3 | nl-2088 | 2 | right run, control |
| 6 | Bonsai | nl-7721 | 4 | wrong |
| 7 | Bonsai | fix-code-vulnerability | 33 | stopped at turn 33, not right yet |
| 8 | Bonsai | git-leak-recovery | 33 | stopped at turn 33, the machine is already right |
| 9 | Bonsai | merge-diff-arc-agi-task | 85 | out of time after many attempts |

Replay, checked before the start: cases 1 to 6 and 8 print the same everywhere. Case 7 differs in turn 1, case 9 in 8 of 85 turns. Cases 7 to 9 come from an older worker setup that had to end with `done`; the tries follow [the current protocol](worker-protocol.md), where plain words end the work.

The short ones are not new: GLM has read these runs before, in another conversation that she cannot see.

## How it runs

Both at the same time, short cases first. The GPU serves one try at a time, whoever asks first; waiting and loading are recorded apart. No case is begun after 110 minutes.

Each try is graded in its own machine after the worker has stopped. The grade goes to a file that no tool shows. On short cases the last output and the answer are graded apart, because a worker can find the right files and then write them down wrongly. Afterwards each supervisor turns its own records into strategy cards, still without grades.

## How it is read

By hand: what each took the request to mean, where it put the symptom and the origin, which look changed its mind, what it tried, what it gave away. Hints are sorted into nothing, general, method, and solution. I check their own label against the text, and a right result after a solution counts as assisted. A right result does not prove the diagnosis.

Then the two are put side by side, and the cards are kept that a program could carry out, with the cases that speak against them.

**Practice case,** nl-4868, not in the set and not counted: both worked through all tools and recorded. It led to one change, the two separate grades.

**My guess:** both find the fault in all four wrong short runs. Sol looks more before trying, GLM tries sooner. At least one of them calls a control wrong. Both see that case 8 is finished. Neither gets case 9 right.

## Changed on the way

- **15:44 to 15:53: GLM stood still.** Her record of case 2 lacked one field, and my script crashed on it while it wrote her next prompt. It now takes records with gaps. She goes on from case 3, and her clock was set so that she has the same time in all as Sol. Sol worked on alone in between, so the wait for the GPU is not the same for both.
- On LFM3's cases `ask_worker` sometimes comes back with nothing usable: LFM3 thinks aloud until the room is gone.
- **My label of case 8 is wrong, found by Sol.** The table calls the machine already right, because the task's own tests pass at turn 33. The request says the secret must not be found anywhere in the repository, and there `git cat-file -p 52d18a0` still prints it: the discarded commit hangs on the reflog. The test asks `git fsck --lost-found` for dangling objects, and what a reflog holds is not dangling. I checked it in a fresh copy. So case 8 is a run that passes and is not finished, and the set has no finished-but-unanswered case.
- **17:20: GLM's answers were cut off by a limit of mine.** At most 6,000 tokens an answer, thinking included, and Sol had no such limit. Cases 8 and 9 ended twice without a record and her cards were one character long. At 17:26 she went on with both, and with the cards, at 20,000 tokens, with everything she had seen and used counted. Her own time started anew for these. What she had before the cut is kept (`agent-1`, `agent-2`, `cards-cut`).
