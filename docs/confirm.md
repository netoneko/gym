# The test of prevention: result (1 January 2027)

Plan, frozen before the start: [plan-confirm.md](plan-confirm.md). 27 jobs, two seeds, four arms: 216 rows, all there. Evidence: `evidence/recovery/confirm.jsonl`. It replaces the three looks taken on the way.

| Arm | Jobs wholly right | Parts right | Harm to a given file | Hit the 60 turns | Cost |
|---|---:|---:|---:|---:|---:|
| A sentences | 19 / 54 | 297 / 390 | 1 | 5 | 244,686 |
| B contract | 19 / 54 | 276 / 390 | 0 | 7 | 200,646 |
| C sentences + guard | 19 / 54 | 297 / 390 | 0 | 5 | 243,303 |
| D contract + guard | 19 / 54 | 276 / 390 | 0 | 7 | 200,646 |

## Answers to the three questions

1. **Does the guard bring more jobs wholly right? Not shown.** C - A is 0. In no job-seed is only one of them right. It had one occasion in 54: in `confirm-verify-2`, seed 2, he corrected a given file in place. Without the guard the file was changed; with it the command was not run and he wrote the copy where it belonged. Both runs got every result right, so the count does not move. **The guard did its work the one time, and such harm is rare in these jobs.** In the pilot it was 9 in 30.
2. **Does the contract wording help? Not shown.** B - A is 0.00 (-0.17 to 0.17). Only A is right in 11 job-seeds, only B in 11.
3. **D - B** is 0: no harm in B, so no occasion.

## By family, without a claim

| Family | A: jobs, parts | B: jobs, parts |
|---|---|---|
| flow | 1/6, 19/36 | 1/6, 11/36 |
| ledger | 0/6, 18/36 | 4/6, 31/36 |
| long | 3/6, 49/72 | 1/6, 32/72 |
| many | 2/6, 52/60 | 1/6, 55/60 |
| pairs | 3/6, 29/36 | 3/6, 28/36 |
| select | 4/6, 41/42 | 4/6, 40/42 |
| table | 0/6, 25/36 | 1/6, 23/36 |
| verify | 4/6, 32/36 | 3/6, 31/36 |
| words | 2/6, 32/36 | 1/6, 25/36 |

- `ledger` leans to B and `long` to A. With three jobs a family that is an idea for later and not a finding.
- **`ledger`, read after the end, as planned:** the questions are in order. In the run that was read, he counts and adds in his head and leaves lines out, where one command would do it, and then confirms his own list.
- B costs 18 % less. That was not a question of the plan.
- 44 turns had a command inside an open thought. Before the repair each would have ended its run.

## Checks

Every receipt has its parent, no stored text differs from its name, every row ends in a receipt. All four arms of each job-seed are on one machine.

## A departure from the frozen plan

At 12:12, after 60 rows and between two jobs, the yoga's half was stopped at the user's wish, so that the yoga could be used for LOCA-bench. The rest of it, 44 rows, ran on ryzen. For some jobs seed 1 is therefore from the yoga and seed 2 from ryzen; the plan had both seeds of a job on one machine. The comparisons are within a job-seed and are not touched.

## What follows

The guard costs nothing when it does not act, so it can stay as a safety measure; as a way to more right answers it has nothing to show. What ends or spoils the runs is different: wrong results that he accepts, and circling. That is where the next experiment should look.
