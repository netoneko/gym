# 63 fresh short tasks with Bonsai 9B alone

2 January 2027. [Plan](plan-nl3.md), written before. Yoga, seed 1, nobody steps in. Rows, turns and receipts: `evidence/nl3`.

| Of 63 | |
|---|---:|
| **Passed as the older rounds were graded:** what his last command printed, and the files he left | **40** (63 %) |
| One of his outputs would have passed | 47 |
| **Right when all 63 answers are read** | **49** (78 %), 4 open to taste, 10 wrong |

All 63 ended with an answer. Median 25 s and 3 turns a task, 37 minutes in all.

Expected were 45 to 50, and as graded it is 40. The older 50 tasks gave 117 of 150 (78 %) under the same grade, with another prompt, other tools and limits. He now often has the answer, looks at it once more, and the last output is that look. So 63 against 78 does not show that he got worse, nor the reading that he stayed the same: nobody has read the older rounds this way.

**The reading is one person's (Claude's), after the grades were known.** It went over passes as well as failures:
- **Failed and right (11):** fs1-25, fs1-26, fs1-39, fs1-42, fs1-59, fs4-14, nl-11343, nl-11488, nl-11650, nl-12405, nl-5002.
- **Passed and wrong (1):** nl-10355 left out a file in a subfolder; the check asks only that the other one is there.
- **Open to taste (4):** fs1-0 (right pair, and a file without a duplicate beside it), nl-12491 (only the top folders), nl-2733 (searched the whole machine; the task does not say where), fs1-55 (passed; asked for folders, gave the files with their folders).

## The ten that are wrong
| | |
|---|---|
| Stopped at the top folder | nl-10355, nl-6422, nl-9936 |
| Another meaning than asked | nl-10395 (changed, not accessed, in the last hour), nl-1174 (three folders side by side, not one in the other), fs1-29 (`?` as part of a regular expression) |
| Did it and damaged or flattened something | nl-7813 (`foo` inside `food` changed too), nl-7139 (the subfolder was lost in the copy) |
| Had it on the screen and read it wrong | fs1-58 (sticky bit), nl-8889 (links to `test1`) |

**In all ten he says that it is done.** In nl-7813 he checked his work, with a check that could only agree: no `foo` left. None of the ten is a loop.
