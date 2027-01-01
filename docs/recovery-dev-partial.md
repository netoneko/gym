# Recovery: the `dev` jobs so far (1 January 2027, still running)

**Partial.** 28 of 40 first runs: 7 wholly right, 21 failures on which every strategy had its one try. [Plan](plan-recovery.md), frozen before. This table will set the order for the `test` jobs; it is not the answer to whether recovery pays.

Did Bonsai get past the part he had failed? Cost is tokens written + read / 12.

| Strategy | Past it | Mean cost | For 1,000 of cost | Wrong output | Unread input | Repeats |
|---|---:|---:|---:|---:|---:|---:|
| R5 same turn, guard | 3 of 4 | 638 | 1.18 | - | 3 of 4 | - |
| R6 same turn, what failed | 10 of 21 | 428 | 1.11 | 9 of 15 | 0 of 4 | 1 of 2 |
| RF same turn, stock | 9 of 21 | 513 | 0.84 | 7 of 15 | 2 of 4 | 0 of 2 |
| R4 same turn, wide | 9 of 21 | 550 | 0.78 | 7 of 15 | 2 of 4 | 0 of 2 |
| R2 before the part | 1 of 4 | 408 | 0.61 | 1 of 3 | - | 0 of 1 |
| R1 into the thought | 5 of 21 | 389 | 0.61 | 5 of 15 | 0 of 4 | 0 of 2 |
| R7 same turn, python script | 6 of 21 | 530 | 0.54 | 6 of 15 | 0 of 4 | 0 of 2 |
| R3 same turn, cold | 5 of 21 | 445 | 0.54 | 4 of 15 | 1 of 4 | 0 of 2 |
| R0 start over | 8 of 21 | 1250 | 0.30 | 5 of 15 | 2 of 4 | 1 of 2 |

- **Starting over works about as often as going back to the failed turn, and costs more than twice as much.**
- **Telling what failed (R6) has not mended more than the same place without a word (RF),** only cheaper so far.
- **The guard fits one kind of failure and does best there.**
- **The python script (R7), good in the [smoke jobs](recovery-preliminary.md), is not good here.**
- On 16 of 21 failures at least one strategy worked. That is the most a perfect choice could have got from one try, and it is no policy.

Small numbers: a difference of three or four in twenty is luck as likely as not. Two seeds of a job are not two jobs.

## By failure

| Job | Kind | Strategies that got past it |
|---|---|---|
| `flow-1` seed 1 | wrong output | R1, R2, R6, R7 |
| `flow-1` seed 2 | wrong output | R0, RF, R4 |
| `flow-3` seed 1 | unread input | R0, RF, R4, R5 |
| `flow-3` seed 2 | unread input | R3, R5 |
| `long-1` seed 1 | wrong output | **none** |
| `long-2` seed 1 | unread input | **none** |
| `long-3` seed 1 | wrong output | R1, R3, R6, R7 |
| `long-3` seed 2 | wrong output | R0, R1, RF, R3, R4, R6 |
| `long-4` seed 1 | unread input | R0, RF, R4, R5 |
| `many-1` seed 1 | wrong output | R0, R1, R4 |
| `many-3` seed 1 | repeats | **none** |
| `many-4` seed 1 | wrong output | RF, R6, R7 |
| `select-1` seed 1 | wrong output | R0, RF, R3, R4, R6 |
| `select-1` seed 2 | wrong output | RF, R3, R4, R6 |
| `select-2` seed 1 | wrong output | R0, R1, RF, R4, R6, R7 |
| `select-3` seed 1 | repeats | R0, R6 |
| `select-3` seed 2 | wrong output | R4, R6 |
| `select-4` seed 2 | wrong output | R6, R7 |
| `verify-1` seed 1 | wrong output | RF, R7 |
| `verify-2` seed 1 | wrong output | **none** |
| `verify-4` seed 1 | wrong output | **none** |

## A warning: stepping in too early

One smoke job, `pairs`, run to the end by whole policies with a cap of 6,000 and the order written by hand:

| Policy | Parts right | Wholly right | Cost |
|---|---:|---|---:|
| none | 6 of 6 | yes | 4961 |
| rules | 5 of 6 | no | 6061 |
| retry | 2 of 6 | no | 6000 |
| ranked | 5 of 6 | no | 6061 |

Left alone, Bonsai went back by himself and mended his mistake. What the plan calls a certain failure is a mistake he has moved on from, not one he can never mend. So `none` is a comparison that matters in `test`. One job.

Rows: `evidence/recovery/dev-partial.jsonl`.
