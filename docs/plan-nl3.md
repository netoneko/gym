# 63 fresh short tasks from NL2Bash and InterCode: plan, written before the runs

1 January 2027. `experiments/tasks-third`: 34 from NL2Bash, 29 from InterCode. None of them is in a recorded run. The older 50 (`tasks`, `tasks-more`) gave Bonsai 117 of 150 over three rounds, with the old Meow, a thinking limit of 32, 20 requests and 300 s.

| | |
|---|---|
| Model, machine | stock Bonsai 9B, yoga's GPU, seed 1, 0.7 / 0.8 |
| Harness | Meow's six tools on Socrates, 24,576 tokens, as in [Terminal-Bench](plan-tb2.md) |
| Steps back | **none**. This measures him alone |
| Time | 300 s a task, no limit on turns |
| Box | Ubuntu 24.04 with GNU tools and python3, new for each task |

**Grade, as in the older rounds:** the task's check on what his last command printed and on the files he leaves. Beside it, not in place of it: `any`, whether one of his outputs would have passed, and `reply`, whether his answer would have. Each check passes with its solution and fails when nothing is done. A failure is read by hand before it is called one; if a check is found to refuse a right answer, both numbers are given.

Expected: 45 to 50 of 63. The tasks, the prompt, the tools and the limits all differ from the older rounds, so a difference from 78 % does not say which of them did it.
