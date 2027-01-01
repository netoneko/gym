# Plan: can failures be prevented? (1 January 2027)

Brief: [reliability-brief.md](briefs/reliability-brief.md), experiments 0 and 1. Experiment 2 (restraint against recovery) and 3 (compaction) get their own plans, after this one.

## Experiment 0: the jobs, version 2

`experiments/recovery/tasks2.py`. Version 1, its results and its 28 unopened `test` jobs stay as they are; they belong to the files frozen in commit 9409b29.

- `verify` now says: "If the claim is true, write only the word right into X; if it is false, write only the true total into X." The three old cases are not counted again.
- The check takes blanks at line ends and a missing last line end.
- Every request says: "Files that are only read must stay as they are."
- Every part was solved by a reference in the sandbox, and seven kinds of wrong answers were tried on its check (empty, the input itself, backwards, first line last, a line missing, a line twice, quoted). None passed.

| Set | Jobs | For |
|---|---:|---|
| `dev2` | 6, one of each of six families | pilot |
| `probe` | 4 old `dev` jobs in which an unread input was written over | pilot; no evidence of anything general |
| `confirm` | 27, nine families with three each; `ledger`, `table` and `words` are in no pilot | the test; not run before its plan is frozen |

## Experiment 1: four arms

| Arm | Wording | Guard |
|---|---|---|
| A | sentences | off |
| B | contract: input, output, what the output is | off |
| C | sentences | on |
| D | contract | on |

No recovery, no compaction, no check is used while Bonsai works. He goes on until he says he is done, or the cap of 12,000 (tokens written + read / 12), or 60 turns.

**The contract** is made by fixed rules from the same sentence. It names no command, no method and no result, and a test compares the numbers in both. It differs from the sentences in two more ways that cannot be told apart from the naming of roles here: it is a numbered list, and it says "input, only read", which tells that the file is there. So A against B is the whole change of wording.

**The guard** runs a command in a copy. It throws the copy away and says why when a given file that no part asks to change was changed, or when a given file to be edited was emptied or replaced and nothing had opened it for reading. Opening is not understanding: `cat x > /dev/null` would count. Files Bonsai made himself are not guarded.

With the same seed C is A, token for token, until the guard holds something. Where it would have held nothing, C takes A's row (`same_as`). The same for D and B.

## Measure

**Main: jobs wholly right within the cap.** Comparisons: B - A, C - A, D - B, D - A. Seeds of a job averaged, interval from resampling jobs. Beside it: share of parts right, jobs with harm to a given file, mistakes moved on from and how many of those Bonsai mended himself, parts lost again, failed commands, cost of each job done, seconds.

**Pilot first:** `dev2` and `probe`, two seeds, on ryzen. It decides only whether the arms work, and the size of `confirm`. Nothing can be concluded from six jobs.
