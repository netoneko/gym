# Recovery: first numbers from the smoke jobs (1 January 2027)

**Preliminary. Seven throwaway jobs, one seed, one try for each strategy, on ryzen.** They were run to test the machinery before the [plan](plan-recovery.md) was frozen, and decide nothing. The `dev` and `test` jobs are others.

Did the strategy get Bonsai past the part he had failed, and at what cost (tokens written + read / 12)? n/a: cannot be used at that place; -: not run.

| Job | First run | R0 start over | R1 into the thought | R2 before the part | RF same turn | R3 cold | R4 wide | R5 guard | R6 what failed | R7 python script |
|---|---|---|---|---|---|---|---|---|---|---|
| `select` | repeats | **yes** 1089 | no 401 | **yes** 1089 | **yes** 784 | **yes** 1354 | **yes** 472 | n/a | **yes** 263 | no 719 |
| `flow` | wrong output | **yes** 1069 | **yes** 3481 | no 2079 | no 1444 | no 701 | **yes** 1451 | n/a | no 903 | **yes** 966 |
| `long` | wrong output | no 1530 | **yes** 470 | no 1530 | no 900 | no 673 | no 1423 | n/a | no 617 | **yes** 221 |
| `many` | wholly right | - | - | - | - | - | - | - | - | - |
| `verify` | wrong output | **yes** 1236 | no 323 | **yes** 1236 | no 351 | no 343 | no 1263 | n/a | no 623 | no 513 |
| `pairs` | wrong output | no 1654 | **yes** 444 | n/a | no 462 | **yes** 312 | **yes** 130 | n/a | no 285 | **yes** 434 |
| `ledger` | wrong output | - | - | - | - | - | - | - | - | - |
| **All** | | 3 of 5 | 3 of 5 | 2 of 4 | 1 of 5 | 2 of 5 | 3 of 5 | - | 1 of 5 | 3 of 5 |

- **Six of seven jobs failed at first.** There is enough to recover from.
- **Each of the five failures that were tried out was got past by at least one strategy.** R0 and R7 each manage three, not the same three, and together all five. Seen afterwards, with five failures; the `dev` jobs will tell.
- **R7 costs less than half of R0 here.**
- **Past the part is not the whole job.** Whole jobs are the question of the `test` runs.
- R5 has had no case: no input was written over.
- `select` was stuck: Bonsai read the same files again and again. In `select`, `long` and `verify` R2 and R0 were the same try; R2 is now not used there.
- `ledger` was stopped after its first run, to make room for the `dev` jobs.

Rows: `evidence/recovery/smoke.jsonl`.
