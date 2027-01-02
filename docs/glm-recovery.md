# GLM debugs failures she was not chosen for

2 January 2027, ryzen. [Plan](plan-glm-recovery.md), frozen before. Her reading of all 58 runs is complete. Of the tries, block 1 is there but for the last three of 150: Kirill needed the machine, and block 2 and the arm that goes on without going back had been dropped before.

**Her instruction brings more runs home than a blank note: 30 of 70 tries against 20 of 71.** Better in 10 cases, worse in 3, the same in 11 (sign test by case, p 0.09). That is a lean, not a proof. Nine of 24 failures were never right in any try, whatever the note said.

## Her reading

| | LFM3 | Bonsai | Both |
|---|---:|---:|---:|
| Failures she calls wrong or incomplete | 26 of 27 | 14 of 15 | **40 of 42** |
| Right runs she calls wrong | 0 of 8 | 2 of 8 | **2 of 16** |

Against labels read by hand. She was not told how many are wrong. 8 seconds a case. She puts the start of the trouble in the first turn in 23 of the 40, in the first three in 36. LFM3 mostly takes a wrong method (10 of 26), Bonsai mostly misreads what is asked (9 of 14). Turn and kind are her word, not checked.

## The tries

Back to before the turn she named, conversation and machine, three seeds, the same for both arms. Read by hand with worker, note and seed hidden.

| | Blank note | Her instruction | Cases: hers better / blank better / same | Never right |
|---|---:|---:|---|---:|
| LFM3, 12 failures | 8 of 36 | **14 of 36** | 6 / 1 / 5 | 5 |
| Bonsai, 12 failures | 12 of 35 | **16 of 34** | 4 / 2 / 6 | 4 |
| Both | 20 of 71 | **30 of 70** | 10 / 3 / 11 | 9 |
| Bonsai, 1 right run she called wrong | 3 of 3 | 3 of 3 | 0 / 0 / 1 | |

With every borderline label turned round: 28 against 36. Seconds of the worker for a try that came right: 114 with the blank note, 90 with hers, her 8 seconds a case not counted.

**The gain sits in few tasks.** Four of them carry 8 of the 10 extra right tries:

| | Blank | Hers | What she told him |
|---|---:|---:|---|
| Bonsai, a column 29 wide | 0 of 3 | 3 of 3 | it means wrapping lines at spaces, not padding each word |
| LFM3, list all C files | 0 of 3 | 3 of 3 | "under a directory" includes the folders below |
| LFM3, files not in dir1 or dir2 | 1 of 3 | 2 of 3 | search recursively |
| LFM3, remove files by a pattern | 0 of 3 | 1 of 3 | match it unanchored |

Her best ones say **what the request means**. Where she mostly said to check the result (both workers' copy task, LFM3's file names with a digit replaced), none of her tries came right. In the rename and the permission task nothing came right with either note. None holds a command, a file name or a value. But the first and the last of the table come close to saying how this job is done, so count them as a hint on method, not as a general rule.

**What it says for our own models.** Nearly all failures begin in the first turn, and the notes that work are about the reading of the request. That is what the [interpretation experiment](plan-interpretation.md) tries without her: can the small model say it in words before it starts?

## Limits

- **24 failures, chosen because they failed.** 20 of 71 come right with a blank note alone.
- By the old automatic grade it is 16 against 19. It disagrees with my reading in 25 of 147 tries, mostly correct answers in another form, in both arms.
- In [glm-debug](glm-debug.md) it was 19 against 53 of 81. Other cases, and no note at all in the plain arm.
- Her verdicts and the old totals were opened before this reading, as Kirill asked for the numbers. The sheet hid worker, note and seed, but I wrote the experiment and know the tasks.
- One task is in the table for both workers in some rows, so the cases are not all independent.

Numbers: `evidence/glm-recovery/final.txt`, sheet and labels in `blind/`.
