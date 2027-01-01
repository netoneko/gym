# Recovery: the `dev` jobs so far (1 January 2027, still running)

**Replaced by [recovery-dev.md](recovery-dev.md), which is complete and names two faults of the jobs.**

**Partial, second state.** Of 40 first runs, 37 first runs: 9 wholly right, 28 failures. The yoga's half is complete, ryzen is on its last jobs. [Plan](plan-recovery.md), frozen before. This table will set the order for the `test` jobs; it is not the answer to whether recovery pays.

Did Bonsai get past the part he had failed? One try each. Cost is tokens written + read / 12.

| Strategy | Past it | Mean cost | For 1,000 of cost | Wrong output | Unread input | Repeats |
|---|---:|---:|---:|---:|---:|---:|
| R2 before the part | 2 of 5 | 399 | 1.00 | 2 of 4 | - | 0 of 1 |
| R6 same turn, what failed | 11 of 28 | 432 | 0.91 | 10 of 18 | 0 of 8 | 1 of 2 |
| R4 same turn, wide | 12 of 28 | 521 | 0.82 | 8 of 18 | 4 of 8 | 0 of 2 |
| R5 same turn, guard | 5 of 8 | 777 | 0.80 | - | 5 of 8 | - |
| RF same turn, stock | 10 of 28 | 510 | 0.70 | 7 of 18 | 3 of 8 | 0 of 2 |
| R7 same turn, python script | 9 of 28 | 513 | 0.63 | 9 of 18 | 0 of 8 | 0 of 2 |
| R1 into the thought | 6 of 28 | 400 | 0.54 | 5 of 18 | 1 of 8 | 0 of 2 |
| R3 same turn, cold | 7 of 28 | 481 | 0.52 | 5 of 18 | 2 of 8 | 0 of 2 |
| R0 start over | 9 of 28 | 1189 | 0.27 | 5 of 18 | 3 of 8 | 1 of 2 |

- **Starting over (R0) costs two to three times as much as going back to the failed turn and does not work more often.**
- **The kind of failure matters:** R6 and R7 help after a wrong output and have never helped after an unread input was written over.
- **The guard (R5) mends about as many unread inputs as wide sampling (R4).** It stops the overwriting each time; the command after it must still be right.
- Small numbers: a difference of three or four is luck as likely as not, and two seeds of a job are not two jobs.

## By failure

At least one strategy worked on 22 of 28.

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
| `dev-select-1` | 1 | yoga | wrong output | R0, RF, R3, R4, R6 |
| `dev-select-1` | 2 | yoga | wrong output | RF, R3, R4, R6 |
| `dev-select-2` | 1 | ryzen | wrong output | R0, R1, RF, R4, R6, R7 |
| `dev-select-3` | 1 | yoga | repeats | R0, R6 |
| `dev-select-3` | 2 | yoga | wrong output | R4, R6 |
| `dev-select-4` | 2 | ryzen | wrong output | R6, R7 |
| `dev-verify-1` | 1 | yoga | wrong output | RF, R7 |
| `dev-verify-1` | 2 | yoga | wrong output | R7 |
| `dev-verify-2` | 1 | ryzen | wrong output | **none** |
| `dev-verify-4` | 1 | ryzen | wrong output | **none** |

## A warning: stepping in too early

One smoke job, `pairs`, run to the end by whole policies with a cap of 6,000 and the order written by hand:

| Policy | Parts right | Wholly right | Cost |
|---|---:|---|---:|
| none | 6 of 6 | yes | 4961 |
| rules | 5 of 6 | no | 6061 |
| retry | 2 of 6 | no | 6000 |
| ranked | 5 of 6 | no | 6061 |

Left alone, Bonsai went back by himself and mended his mistake. What the plan calls a certain failure is a mistake he has moved on from, not one he can never mend. So `none` is a comparison that matters in `test`. One job.

Rows: `evidence/recovery/dev.jsonl` (complete).
