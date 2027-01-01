# Turns that bring nothing

1 January 2027. The idea and the first analysis came with the user's review of today's runs: count new *observations* and not new *commands*. A turn is dull if it shows no line that this run has not seen, changes no file and changes no task. Checked here, and then tried on runs that the thresholds were not taken from. Nothing was run with a model: `python3 experiments/icarus/stagnation.py`.

## Today's ten runs: the numbers hold
Reproduced from the receipts: NetBSD seed 2 has 41 dull turns of 60, `meeting` 6 of 25, the story 2 of 19, and the seven right runs 0 to 5 each. "3 of the last 5" fires in NetBSD seed 2 at turn 6 (46 seconds; the rule for repeats needed turn 18, 152 seconds) and in `meeting` at turn 13 (315 seconds; turn 15, 377 seconds). It fires in none of the seven right runs.

## 54 older errands: "3 of 5" stops too many right runs
The errands of 30 December: 22 right, 32 not. Their logs do not say which files changed, so a call that writes counts as a change the first time it is made. Nine of them had the fault of the old Meow that answered several questions one turn late, which makes dull turns of its own; they are left out on the right.

| dull turns | all 54: right runs stopped | others caught | without the fault, 45: right runs stopped | others caught | half of the catches by |
|---|---:|---:|---:|---:|---:|
| 2 of 3 | 9 of 22 | 22 of 32 | 5 of 16 | 19 of 29 | 47 s |
| 3 of 4 | 8 of 22 | 21 of 32 | 5 of 16 | 18 of 29 | 110 s |
| **3 of 5** | **9 of 22** | 21 of 32 | **5 of 16** | 18 of 29 | 77 s |
| 4 of 5 | 6 of 22 | 19 of 32 | 3 of 16 | 17 of 29 | 129 s |
| **5 of 6** | **4 of 22** | 17 of 32 | **1 of 16** | 15 of 29 | 128 s |
| 8 of 10 | 3 of 22 | 15 of 32 | 1 of 16 | 13 of 29 | 148 s |

- **The signal is real.** It catches more than half of the failures, most on the web, with four minutes and more of work still to come.
- **"3 of 5" is too eager.** None of seven today, five of sixteen there. Of those five, two were nearly done (`dispatch` turn 32 of 39, `meeting` turn 21 of 23); three were in the middle of work that came out right (`iceland`, `html4`, `meeting`).
- **"5 of 6" keeps most of the catches with one false stop of 16.** But that is now picked on these runs, and it would not have caught today's `meeting`. It needs fresh runs like any other.
- **A stop is not a loss by itself.** What it costs to go back in a run that would have been right is not known. And a catch is not a rescue.

## What follows
- **What to do matters as much as when.** In NetBSD the three steps back of the rules kept the idea that failed; the start of the job, and GLM's turn 2, did not. Dull turns also say *where* to go: to the turn before the first of them.
- **A finished job looks like a stuck one.** In `meeting` today the file was right for 190 seconds while he checked it. Going back would throw it away. If a file exists and has not changed through the dull turns, the better question is whether he is done.
- **The story is a different failure** and this does not see it: new pages all the way, wrong conclusions.

## Next, on fresh jobs
Rules version 2, fixed before the first run: "5 of 6" proposes going back to before the first dull turn; if a result exists and stays the same, ask him to finish instead. Against version 1, the same seeds, jobs that are in none of these sets.
