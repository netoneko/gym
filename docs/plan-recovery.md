# Plan: which way back is worth its cost? (1 January 2027)

Brief: [recovery-runtime-brief.md](briefs/recovery-runtime-brief.md). Code: `experiments/recovery/`. Files frozen by `experiments/recovery/frozen.sha256` after the smoke jobs and before the first `dev` job.

## What the runtime may know

The request, the parts of the job, and for every part a check that says only passes or does not, like a test suite. **Every policy has the same checks, the ordinary retry too**, so a gain is never the gain of having checks. Bonsai is told at most that a part did not pass, never what is right. A job without checks is another question, not answered here.

**A failure is certain** when Bonsai goes on to another file, or finishes, while a part it wrote does not pass; when it wrote the same part wrong three times; when the same command gives the same answer for the third time and nothing more has passed since (seen in the pilot: two files read 15 times over); when a file that had to stay was changed; when a file to be edited was emptied or replaced unread and is not right afterwards; or when it ends with a part missing. Until then it may mend itself. **A program that is not installed** is marked on the failure as a kind of its own: Bonsai is then told what is missing, no temperature is tried. Before any run a preflight looks for 46 usual programs in the sandbox; and starts four; if one is missing, nothing runs.

## Jobs

Seven families, all new: `select` (find the right command), `flow` (each part needs the one before), `long` (the same, 12 parts), `many` (10 small duties, some in place), `verify` (claims that may be wrong), `pairs` (two files a part), `ledger` (questions about one table). `dev` 20 jobs, families 1 to 5; `test` 28 jobs, all seven, so **two families that no choice was made on**. Two seeds. The seven old runs were for building only.

## Strategies

`registry.json`, version 1: R0 to R7 of the brief, and RF, stock settings at the same place as R3, R4, R6 and R7, which are compared with it and not with R0. A strategy that cannot be used at a place is written down as such, never replaced.

## Steps

1. **`dev`, matrix.** From every first certain failure each strategy once. Does the part pass afterwards, and at what cost? This is one try each: good for an order, not for fine differences.
2. **Choose on `dev` only**, by `rank.py`, whose rule is fixed before the matrix runs: for each kind of failure, parts mended for each unit of cost, a kind with few cases leaning on the rest. It writes `registry.json` version 2 with the order for `ranked` and the best single strategy, `fixed`. The first order, written by hand, is only for the smoke jobs; `bench.py` refuses the test jobs with it. Then `registry.json` is frozen again.
3. **`test`, policies:** `none`, `retry` (R0 always), `ranked`, `fixed`, `rules` (as ranked, but changes what Bonsai is told once the same wrong file comes twice), `random`. The first run is done once for a job and seed and shared.
4. Compaction is built and tested, and off here. It gets its own plan.

## Cap and machines

One job done without a failure cost 2,943 in the smoke runs, so an attempt is taken as 3,000. **Cap: 12,000, four attempts;** results are read off at 3,000, 6,000 and 12,000, the main question at 12,000. Order of the work on `test`: `retry` and `ranked` for all jobs, then `none` and `fixed`, then `rules` and `random`; if time runs out, whole policies are missing and not single jobs.

Ryzen (Vulkan) and the yoga (ROCm under Akuma, the sandbox still on ryzen) share the jobs, every second one each. **A job stays on one machine with all its strategies and policies**, as the same seed writes other words on another GPU. Both give the same run twice for the same seed.

R2 is not used when it would be the same place as R0.

## Measure

**Main question, one: jobs wholly right under the same cost cap, `ranked` minus `retry`,** over the 28 test jobs, the two seeds of a job averaged, interval from resampling whole jobs. Everything else is exploratory.

Cost = tokens written + tokens read / 12 (reading is that much faster on ryzen), over every branch, also the rejected ones; seconds beside it. The cap also cuts in the middle of a turn, and a job counts only if it was done within it. Kept states are on for all. A smaller budget is read off the same run, since no policy looks at what is left. Wholly right: Bonsai has finished, every part passes, and the given files are as they were.

Energy is not measured.
