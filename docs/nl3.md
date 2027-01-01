# 63 fresh short tasks with Bonsai 9B alone: preliminary, 35 of 63

2 January 2027, runs still going. [Plan](plan-nl3.md). Yoga, seed 1, nobody steps in. Rows: `evidence/nl3/rows.jsonl`.

| Of 35 | |
|---|---:|
| Passed as the older rounds were graded: what his last command printed, and the files | **25** |
| One of his outputs would have passed | 29 |

All ended with an answer, none ran out of time.

**The failures among the first 35, read by hand (one person's reading: Claude's).** In six the answer he gave is right and the check looks elsewhere: `fs1-25`, `fs1-26`, `fs1-39`, `fs1-42`, `fs1-59` (he looked once more after he had it, or listed the files and counted them in his answer) and `fs4-14` (his output had quotes round it). `fs1-0` is a matter of taste: the right pair, and a file without a duplicate listed beside it. Wrong: `fs1-29` (took `?` for a regular expression), `fs1-58` (sticky bit), `nl-10395` (an old file among the recent ones). The ones that passed are not read yet.

Terminal-Bench 2, second batch: one of twelve is finished, `cancel-async-tasks`, failed with 5 of 6 checks.
