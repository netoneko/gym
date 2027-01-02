# Say what is asked for before doing it

2 January 2027, yoga. [Plan](plan-interpretation.md), frozen before. 33 runs that had failed: 17 of LFM3, 16 of Bonsai. The worker first says in words what is asked for, and then does it with that reading in view. All readings and all runs were read by hand, without worker, arm or grade.

## Answer

**No. None of it beats a blank note.**

| Arm | Right of 33 | LFM3 of 17 | Bonsai of 16 | Against blank: better, worse | p |
|---|---:|---:|---:|---:|---:|
| **N** blank note | 13 | 6 | 7 | | |
| **B** his own reading, not judged | 15 | 7 | 8 | 8, 6 | 0.79 |
| **C** judged by himself | 16 | 8 | 8 | 8, 5 | 0.58 |
| **E** judged by the other model | 15 | 7 | 8 | 8, 6 | 0.79 |
| **D** C, and choosing between several readings | 15 | 8 | 7 | 8, 6 | 0.79 |
| **F** E, and choosing between several readings | 14 | 7 | 7 | 7, 6 | 1.00 |

Turning the borderline cases round changes the numbers to 13 for N and 17 to 19 for the others. That leans their way and is still not much. The automatic grade says the same: N 13, B 16, C 18, E 16, D 16, F 14. The largest part of the difference to mine is the copy task nl-871, which it passes and I do not: the copy is there, with a copy of itself inside, and the worker ends without knowing that he is done.

**22 of the 33 come right in some arm.** What looks like a method is mostly another try.

## Why

**Bonsai knows what is asked.** 15 of his 16 first readings are right. 8 of 16 runs are. He fails in the doing: a copy of a folder into itself tried 20 times, a link made in the wrong folder, a search of `/tmp` instead of `./tmp`, a backup named `A.bk` where `A.java.bk` was asked for.

**LFM3 often does not.** 8 of his 17 first readings are right, 7 wrong, 2 missing. With a right reading he got 6 of 11 different runs right, with a wrong one 4 of 15. That fits the idea, but easy tasks give right readings and right runs both.

**Judging did not help.** Of 8 wrong readings Bonsai refused 3 and LFM3 2 (one verdict of his was unreadable). Of 23 right ones Bonsai refused 5 and LFM3 2. **After all judging and rewriting no more readings were right than before:** 23 at the start, 22 or 23 after one round, 21 or 22 with several to choose from. The other model as judge was no better than one's own.

**A wrong reading does damage too.** Once Bonsai took "answer y to all prompts of rm -rf foo" for a safety test and refused.

## For Sage

- No reading step for Bonsai. His help must come while he works: the repeated call, the result never looked at.
- For LFM3 a right reading may be worth something, but he cannot make it himself and neither model can judge it.
- **Every later experiment on failed runs needs the blank note.** It turns 4 in 10 by itself.

## Limits

One seed an arm. Short shell tasks only. Arms share a run where their reading is the same: 87 real runs stand behind 198. I had opened the automatic totals of the first round before reading by hand, because Kirill asked for the data; the second round was frozen. The label is mine alone, and "in the current directory" can be argued about in two tasks.

My guess before: N 7, B 11, C 11, E 12, D 11, F 12, and 24 of 33 first readings right. The readings I had nearly right (23). The blank note I had far too low.

Data: `evidence/interpretation/`: `readings.jsonl`, `runs.jsonl`, `rows.jsonl`, `blind/` (sheets, labels, keys), `final.txt` (`experiments/interpretation/score.py`).
