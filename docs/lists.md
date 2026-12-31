# Does a list help Bonsai?

31 December 2026. 276 runs, stock Ternary-Bonsai-2-9B, by [the plan](plan-lists.md) frozen before the first of them. Numbers: `evidence/lists/main.txt`; the runs: `evidence/lists/runs.jsonl.xz`.

**Not measurably, for shell work of up to 20 small parts.** A list that is there from the start is as good as one Bonsai makes, and both are as good as the parts written out twice in plain text.

| 15 jobs of 7 and 20 parts, 45 runs an arm | Parts right | Whole jobs right | Turns | Seconds |
|---|---:|---:|---:|---:|
| `bash`: no list | 84.6% | 17 | 20 | 80 |
| `free`: told to make a list | 89.0% | 24 | 39 | 134 |
| `given`: the list is there | 89.2% | 22 | 30 | 126 |
| `text`: the parts said twice | 89.1% | 20 | **18** | 83 |

- **The test:** `given` minus `free` +0.2 points [-3.2, +4.6], p = 0.97.
- `given` minus `text` +0.1 points [-6.3, +5.3]. The plan says that this counts against lists.
- Against `bash`, both list arms are 4 to 5 points ahead (`given` [+1.2, +9.2], `free` [+1.7, +8.0]). This was not the test, five pairs were looked at, and without the two chains `given` is 2.3 points ahead (p = 0.09), `free` 2.9. `text` is behind `bash` in 7 jobs and ahead in 4: its mean rests on a chain.
- The jobs were easy: most runs get 17 to 20 of 20. So the answer is for work like this, not "never".
- Jobs of one and three parts come out right nearly always. For one part the list costs a turn and gives nothing.

## The first round looked better than it was

After one seed `given` led `free` by 6.3 points, nearly all of it from one job: 20 of 20 against 2 of 20. With three seeds that job gave 20, 2 and 2, and the lead was gone. `evidence/lists/first-round.txt`.

## What goes wrong instead

- **Not forgetting.** Most parts that fail were tried and done wrong: `port 8080` where the file says `port=8080`. A list cannot mend that.
- **One wrong command, then everything after it.** Both chains ask for "reverse order of lines". `rev` turns round the letters of each line; `tac` was needed. In 17 of 24 chain runs Bonsai wrote `rev`, and 16 of the 17 ended wrong. The one that came through printed the file after the step, saw it and did it again. Looking at the result of each step is a better candidate than a list. It is a hint from two jobs, not a result.

## Its ticks cannot be trusted

In `given`, at the end: of 382 parts marked done 66 were wrong (17%), and of 593 that were right 271 were still open. A runtime has to test for itself.

## A promised list is made

57 `free` runs of three parts and more. 45 opening thoughts speak of a list, by a rule on their words: 43 begin with it, 1 makes it later, 1 never. Of the 12 that do not speak of one, 3 make one. So there is hardly a broken promise to repair here; this arm is told to make a list, and the old jobs were not.

## What this means for the brief's gates

Gate A asks whether a list is useful. For these jobs: no. Steering Bonsai towards lists has no case here, and the cause of lists (gate C) is not worth a search until work is found where they matter. Candidates: work longer than the context, where the list outlives the text, and work that is broken off and taken up again. Neither was tested.

## Notes

- Half the jobs ran on each machine, all four arms of a job on the same one. The yoga's server was killed for lack of memory during `mid-1`, seed 12, and went on after a reboot; the broken run was made again. The time of `short-2 bash 13` is wrong (the server stood still for two minutes).
- The three pilot jobs are not in these numbers.
