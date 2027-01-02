# Plan: four general rules in the prompt, on tasks they were not written for

2 January 2027, yoga's GPU, frozen before any of these tasks was run. Code: `experiments/rules`.

**Question.** In [GLM's debugging](glm-debug.md) one sentence from her took the restarts from 19 to 53 right of 81. But each sentence was tested on the mistake it was written for. Do four general ones, in every prompt, help on fresh tasks? Do they spoil what was right?

**The rules** (`rules.txt`) are mine, boiled down from hers. They were committed (04794d1) before I had looked at any new task:
1. Files in, under or of a folder include those in its subfolders, unless the request limits it to the top level.
2. If a part of the request would have no effect the way you read it, you have read it wrongly. Read it again.
3. Say only what an output shows, and copy names exactly as they were printed.
4. Before you answer, hold the output against every word of the request.

They stand as four more lines in the prompt's list of how to work, before its last line.

**Tasks** (`battery`): 60 from NL2Bash, the next ones in the shuffle the earlier sets came from, positions 285 to 504, in order. Left out: what is vague, repeats another task, or needs more than files. One (628) fell out because the machine has no bzip2. I chose them and wrote the files and checks knowing the rules. All 60 checks pass the solution and fail an untouched machine.

**Where the request leaves open how deep to look** ("in the current folder"), both readings are right, so that rule 1 cannot win by my definition. These are nl-10668, 11446, 9276, 11981, 8529, 10208, 10126, 10224, 2161, 12252, 8372, 5614, 11504, 8537. Two ask for the top folder only and can be spoiled by rule 1: nl-10201, nl-10067. In nl-4955 and nl-11788 I take "all files except those in folder X" to go into folders, since leaving X out would otherwise do nothing. That favours rule 2; they are named apart.

**Runs.** LFM3 1.7B and Bonsai 9B, each task once without and once with the rules, seed 1, 0.7 / 0.8, 300 s, 24,576, everything else as in `docs/nl3.md`. The order of the two changes from task to task. 240 runs, about two hours.

**Counted:** right when read by hand, without model and arm in sight; then the old grade (the last output and the files). Saved and spoiled, task by task, for each model. The result is the difference between the two, with a sign test. Seconds and turns as well.

**What it cannot show:** whether any four sensible sentences would do the same. There is no arm with other sentences. One seed each.

**My guess (Claude):** fewer than in GLM's test, because most of these tasks go right anyway. LFM3 gains 4 to 8 of 60, Bonsai 0 to 4, and each loses 1 to 3.
