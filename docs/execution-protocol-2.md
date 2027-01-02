# Stepping in after 33 turns, and a way to say "blocked"

2 January 2027, ryzen, second block (08:00 to 12:59). [Plan](plan-execution-protocol-2.md), frozen before; changed once while it ran, see below. First block: [execution-protocol](execution-protocol.md). Evidence: `evidence/execution-protocol-2`. Bonsai 9B, one seed.

**Stepping in after 33 turns solved nothing that going on did not. He never said that he was blocked.**

## W2: after 33 turns

From the same place three ways on, each in a copy of the machine, each with the time that was left.

| Task | At turn 33 | Goes on | Back to a checkpoint | New conversation |
|---|---|---|---|---|
| git-leak-recovery | **right** | right | right | right |
| fix-git | no | **right**, 43 turns | **right**, 34 | no, 52 |
| fix-code-vulnerability | no | no | no, one test short | no |
| merge-diff-arc-agi-task | no | no | no | no |
| cobol-modernization | no | no | no | no |
| sparql-university | no | no | no | no |
| password-recovery | no | no | no | no |
| *openssl-selfsigned-cert, control* | right | right | right | right |
| *log-summary-date-ranges, control* | *ended by itself after 19 turns, wrong* | | | |
| **Right, of the 8 that got there** | **2** | **3** | **3** | **2** |

- **A new conversation is not better.** It lost the one task the other two won. In the run that was thrown out it had been the only one to win that task. So fix-git is a matter of luck, and nothing can be said about the three ways from it.
- **Back to a checkpoint came closest once:** in fix-code-vulnerability it ended with one failed test, the number of the weakness in the report (`cwe-93`). Going on and starting anew failed more. Near is not right.
- **Right and not handed in, again:** in fix-git both right ways ran until the time was up. In git-leak-recovery the work was done at turn 33 and two of three ways went on for 650 s without ending. An outside look at the machine would have saved those 650 s. The turn count would not.
- cobol-modernization had 150 s left at turn 33. Its three ways say nothing.
- **33 turns is no sign of being lost.** Two of eight were right by then.
- The control log-summary-date-ranges was right in the first pass and is wrong now, before W2 had anything to do with it: another draw.

## DE: `error(reason)`

| 22 short tasks | `done` (first block) | `done` and `error` |
|---|---:|---:|
| `error` called | | **0** |
| Right when read, arm hidden, both in one sitting | 14 | 13 |
| Right and handed in | 10 | 7 |
| Ended with `done` | 15 | 12 |
| Old grade | 10 | 7 |
| Seconds | 1,106 | 879 |

The first block says 13 for D. The difference is nl-5002: of three answers that were dropped the first two are wrong and the third is right. By the first answer D is 13, by the last 14.

These tasks are short; most failures there are misreadings that he does not notice, and who does not notice has nothing to report. In the long tasks, where he does get stuck, `error` was not offered. So this is no verdict on `error` for long work. For short work it is a tool more in the prompt and nothing else.

## What went wrong

**A bug of mine made two tasks worthless.** In "goes on" and "back" the turns were counted from 1 again, so two calls could carry one name, and the memory looks calls up by name. Once it folds old calls away, that goes wrong. A new conversation could not have it. fix-git and merge-diff-arc-agi-task were thrown out and run again whole; git-leak-recovery and cobol-modernization had folded nothing in their ways on and stand. The results thrown out were known when I decided it; they are in `w2/spoiled-rows.jsonl`. Fixed, with a test that fails on the old code. I moved the last start from 12:00 to 13:00 for it.

Missing: nothing of the plan. All five known, both fresh tasks and both controls ran.

## My guess, before

"0 to 2 passes among all ways": fix-git came right in two, so at the upper end, leaving out what was right at turn 33. "If one helps it is *again*": wrong. "`error` in at most 2 of 22": right, 0.

## What follows

1. **No watchdog by turn count.** Nothing here supports one.
2. **The gain that is there is in ending**, not in starting over: work that is right and goes on until the time is up.
3. `error` stays out of short tasks.
4. No larger run of W2: to tell 3 of 8 from 2 of 8 would take far more tasks than we have hours.

## Correction, 2 January 2027, 17:00

**git-leak-recovery passes its tests at turn 33, but the job is not done.** The secret can still be read from a blob that the reflog holds, and the request wants it gone from everywhere in the repository. The task's own test does not see it. "Right" in the tables above means "passes the official tests"; for this task that is less than what was asked. Found by Sol in the [debug discovery](plan-debug-discovery.md). The other ways on for this task were not checked again.
