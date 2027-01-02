# Plan: the watchdog after 33 turns, and `error(reason)`

2 January 2027, ryzen's GPU (Vulkan), second block of [the execution protocol](plan-execution-protocol.md), frozen before the measured runs. The brief is Kirill's. Bonsai 9B only: LFM3 did not call `done` once in 45 runs, so an `error` tool would say nothing about it. Code: `experiments/protocol/{watch,run}.py`, sums in `frozen-2.sha256`.

**Questions.** If a job has gone on for 33 turns, is it better to step in than to let it go on? Does he call `error` when he is stuck, and does another way help then?

## W2: after 33 turns
One run in the contract (`done`, version 1's steps back, no W1) up to the end of turn 33. Thrown-away turns count. If it has not ended, its machine is stopped and copied. From that one place three ways on, each in its own copy, each with the time that was left of the task's own limit:

| | |
|---|---|
| on | nothing happens; the seed he had |
| back | to a checkpoint, with another seed and the note of version 1: nothing was undone, these files have changed |
| again | a new conversation: the request, which files have changed, and the last 30 calls with "done" or their error |

No machine is rewound; the copies only let the three be compared from the same place. Programs still running at turn 33 are gone in all three. A fourth copy is graded as it stands at turn 33. With less than 30 s left nothing is done. W2 happens once.

**The checkpoint** is found from the line alone: before the first turn of the error that came most often, if it came in three turns; else before the first call that was made three times; else, or if that lies in the last five turns, before the first turn that changed a file. Never before the end of turn 2.

**Tasks.** Known, beyond 33 turns in the first pass, none passed: git-leak-recovery (had much time left), fix-git, cobol-modernization, merge-diff-arc-agi-task, fix-code-vulnerability. Never run by us: sparql-university, password-recovery (headless-terminal was drawn first, but its own solution fails on our machine). Controls that passed: log-summary-date-ranges, openssl-selfsigned-cert. In this order: known, fresh, controls. The three ways change their order from task to task. Official tests, official time, seed 1. No task is begun after 12:00.

## DE: `error(reason)`
The 22 short tasks of the first block, with `done` and `error`. The first `error` leads back to before the first call that failed, else to the start, with his reason and what has changed. A second one ends the run as failed. The time is that of the one task. Beside it stands arm D of the first block: same tasks, seed and machine, but the prompt now has one sentence and one tool more, so every run may differ from the first turn on.

**Counted.** W2: passed by way, and tests passed by way, beside turn 33 itself; what `on` had and a step in lost. DE: how often he calls it, whether the reason is true, what comes of it; right by hand, blind, beside D.

**Seen before the freeze:** scripted tests, one live trial with W2 set to 3 turns (modernize-scientific-stack, right already at that point and in the ways seen), and two short tasks with DE in which he did not call `error`.

**What it cannot show:** five or six places, one seed. A way that passes one task more is a hint, no more.

**My guess (Claude):** most of it changes nothing: 0 to 2 passes among all ways. If one helps it is `again`. He calls `error` in at most 2 of 22.

## Changed while it ran (2 January, 09:55)

**A bug of mine in `watch.py`, found after three tasks.** In `on` and `back` the turns were counted from 1 again on top of the 33 already there, so two calls could carry one id. The memory looks calls up by id, which goes wrong the first time it folds old calls away. `again` starts empty and cannot have it, so the bug favours `again`.

- git-leak-recovery and cobol-modernization stand: nothing was folded in their ways on.
- fix-git is thrown out: `on` died of it, `back` folded at turn 23 of 33. merge-diff-arc-agi-task too: `back` folded in its turn 40; stopped there.
- Both are run again whole, from the beginning. The results thrown out were known when I decided that: fix-git had passed in `again` only. They are kept in the evidence under `spoiled`.
- Turns now carry their way in the name, and a name that is there twice stops the run. The test fails on the old code. Sums: `protocol/frozen-3.sha256`. Nothing else changed.
- The last task may begin until 13:00 instead of 12:00, to make up for the hour lost.
