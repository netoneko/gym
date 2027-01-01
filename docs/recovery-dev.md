# Recovery: the `dev` jobs (1 January 2027)

**40 first runs: 9 wholly right, 31 failures.** 20 jobs, two seeds, one try for each strategy from each first failure. [Plan](plan-recovery.md), frozen before. It was meant to set the order for the `test` jobs; those are **paused** and unopened. Whether recovery pays for whole jobs is not answered here.

Did Bonsai get past the part he had failed? Cost is tokens written + read / 12.

| Strategy | Past it | Mean cost | For 1,000 of cost | Wrong output | Unread input | Repeats |
|---|---:|---:|---:|---:|---:|---:|
| R2 before the part | 2 of 5 | 399 | 1.00 | 2 of 4 | - | 0 of 1 |
| R6 same turn, what failed | 12 of 31 | 435 | 0.89 | 10 of 20 | 0 of 8 | 2 of 3 |
| R5 same turn, guard | 5 of 8 | 777 | 0.80 | - | 5 of 8 | - |
| R4 same turn, wide | 12 of 31 | 521 | 0.74 | 8 of 20 | 4 of 8 | 0 of 3 |
| RF same turn, stock | 10 of 31 | 495 | 0.65 | 7 of 20 | 3 of 8 | 0 of 3 |
| R7 same turn, python script | 10 of 31 | 518 | 0.62 | 9 of 20 | 0 of 8 | 1 of 3 |
| R3 same turn, cold | 7 of 31 | 465 | 0.49 | 5 of 20 | 2 of 8 | 0 of 3 |
| R1 into the thought | 6 of 31 | 411 | 0.47 | 5 of 20 | 1 of 8 | 0 of 3 |
| R0 start over | 10 of 31 | 1205 | 0.27 | 6 of 20 | 3 of 8 | 1 of 3 |

- **Starting over (R0) works about as often as going back one turn, at more than twice the cost.**
- **The kind of failure matters.** R6 and R7: 10 and 9 of 20 wrong outputs, 0 of 8 unread inputs. The guard has 5 of those 8.
- R2 is first in the table with five tries; that is no result.
- Small numbers: three or four of 31 is luck as likely as not, and two seeds of a job are not two jobs.

## Two faults of the jobs, found by reading what nothing repaired

**1. `verify` asks an unclear question. My fault.** "Write right into tulip.txt if the claim is right; otherwise write the right total": where the claim was true, Bonsai wrote the total, and **the total was correct**. The check wanted the word `right`. Three of the seven failures that nothing repaired are this (`verify-2` seed 1, `verify-4` both seeds). They say nothing of Bonsai. The `test` jobs have the same wording.

**2. All 8 unread inputs come from one way of beginning a request:** "Write nectar.txt with its last line moved to the front into quill.txt". Bonsai reads it as *make* nectar.txt, and makes up what is in it. It happened in 8 of the 12 runs whose request begins so, and in 0 of the other 28. The two old runs of this kind, `chain-3` and `chain-7`, begin the same way ("Write pigeon.txt without its smallest number into glacier.txt"). So this failure is real but is set off by wording, and the guard was tried on one cause only.

## What is left that nothing repaired

| Job | What happened |
|---|---|
| `long-1` seed 1 | "Last line to the front": he put the first line last, with the **same command in six of the seven tries whose command was read**, also after being told that it was wrong |
| `long-2` both seeds | Wrote over an unread input; held back by the guard, and did not get the next step right |
| `many-3` seed 1 | "Put the line begin at the top of lotus.txt": wrote only `begin`, the file was lost; the python script put the line in twice |

## The order the rule gives

Not written into the registry. `evidence/recovery/order.txt`. The best single strategy would be R6. For unread inputs the rule puts R2 first without a single try there, as it leans on R2's five tries elsewhere: a weakness of the rule.

## By failure

At least one strategy worked on 24 of 31.

| Job | Seed | Machine | Kind | Strategies that got past it |
|---|---:|---|---|---|
| `dev-flow-1` | 1 | yoga | wrong output | R1, R2, R6, R7 |
| `dev-flow-1` | 2 | yoga | wrong output | R0, RF, R4 |
| `dev-flow-2` | 2 | ryzen | unread input | R0, R1, RF, R3, R4, R5 |
| `dev-flow-3` | 1 | yoga | unread input | R0, RF, R4, R5 |
| `dev-flow-3` | 2 | yoga | unread input | R3, R5 |
| `dev-flow-4` | 2 | ryzen | unread input | R4 |
| `dev-long-1` | 1 | yoga | wrong output | **none** |
| `dev-long-2` | 1 | ryzen | unread input | **none** |
| `dev-long-2` | 2 | ryzen | unread input | **none** |
| `dev-long-3` | 1 | yoga | wrong output | R1, R3, R6, R7 |
| `dev-long-3` | 2 | yoga | wrong output | R0, R1, RF, R3, R4, R6 |
| `dev-long-4` | 1 | ryzen | unread input | R0, RF, R4, R5 |
| `dev-long-4` | 2 | ryzen | unread input | R5 |
| `dev-many-1` | 1 | yoga | wrong output | R0, R1, R4 |
| `dev-many-1` | 2 | yoga | wrong output | R2, R3, R4, R6, R7 |
| `dev-many-3` | 1 | yoga | repeats | **none** |
| `dev-many-3` | 2 | yoga | wrong output | R7 |
| `dev-many-4` | 1 | ryzen | wrong output | RF, R6, R7 |
| `dev-many-4` | 2 | ryzen | repeats | R6, R7 |
| `dev-select-1` | 1 | yoga | wrong output | R0, RF, R3, R4, R6 |
| `dev-select-1` | 2 | yoga | wrong output | RF, R3, R4, R6 |
| `dev-select-2` | 1 | ryzen | wrong output | R0, R1, RF, R4, R6, R7 |
| `dev-select-3` | 1 | yoga | repeats | R0, R6 |
| `dev-select-3` | 2 | yoga | wrong output | R4, R6 |
| `dev-select-4` | 2 | ryzen | wrong output | R6, R7 |
| `dev-verify-1` | 1 | yoga | wrong output | RF, R7 |
| `dev-verify-1` | 2 | yoga | wrong output | R7 |
| `dev-verify-2` | 1 | ryzen | wrong output | **none** |
| `dev-verify-2` | 2 | ryzen | wrong output | R0 |
| `dev-verify-4` | 1 | ryzen | wrong output | **none** |
| `dev-verify-4` | 2 | ryzen | wrong output | **none** |

Rows: `evidence/recovery/dev.jsonl`. The warning from the smoke job that Bonsai left alone finished by himself is in [the earlier page](recovery-dev-partial.md).
