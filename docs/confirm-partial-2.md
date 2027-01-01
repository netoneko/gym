# The test of prevention, second look while it runs (1 January 2027, 13:39)

Plan, frozen before the start: [plan-confirm.md](plan-confirm.md); first look: [confirm-partial.md](confirm-partial.md). **These numbers decide nothing and change nothing in the run.** 172 of 216 rows; 43 of 54 job-seeds have all four arms. Snapshot: `evidence/recovery/confirm-partial-2.jsonl`.

| Arm | Jobs wholly right | Parts right | Harm to a given file | Hit the 60 turns | Cost |
|---|---:|---:|---:|---:|---:|
| A sentences | 14 / 43 | 235 / 313 | 0 | 4 | 194,849 |
| B contract | 15 / 43 | 229 / 313 | 0 | 6 | 160,063 |
| C sentences + guard | 14 / 43 | 235 / 313 | 0 | 4 | 194,849 |
| D contract + guard | 15 / 43 | 229 / 313 | 0 | 6 | 160,063 |

- **Still no harm, and the guard has still not acted.** C is A and D is B in every row. So far the test cannot say whether the guard helps.
- **Wording makes no visible difference.** Only A is right in 9 job-seeds, only B in 10. B - A is -0.06 (-0.26 to 0.13), averaged over jobs. The first look leaned to A; that is gone.
- B costs 18 % less so far, and that is not a planned result.

Wholly right by family:

| Family | Job-seeds | A | B |
|---|---:|---:|---:|
| flow | 5 | 1 | 1 |
| ledger | 5 | 0 | 3 |
| long | 5 | 3 | 1 |
| many | 5 | 1 | 1 |
| pairs | 4 | 1 | 2 |
| select | 5 | 3 | 3 |
| table | 4 | 0 | 1 |
| verify | 5 | 3 | 2 |
| words | 5 | 2 | 1 |

## A departure from the frozen plan

The plan gives half of the jobs to the yoga for both seeds. At 12:12, after 60 rows and between two jobs, that half was stopped at the user's wish, so that the yoga could be used for LOCA-bench. The rest of it runs on ryzen since 13:37. Words differ between the two machines for the same seed; the four arms of a job-seed stay on one machine, so the comparisons are not touched. The decision was made for the machine's sake, and not because of results.
