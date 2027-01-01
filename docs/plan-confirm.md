# Plan: the test of prevention (1 January 2027)

Written after the [pilot](prevent-pilot.md) and before anybody has run `confirm`. Arms, guard, limits and measures are those of [plan-prevent.md](plan-prevent.md); only what is named here is different.

## Repaired since the pilot

1. **Socrates** (`sage/sage-socrates/src/engine.rs`): a turn that ends inside the thought, with whole and readable calls as its last words, is an action and no longer an answer. Nothing is added to what Bonsai wrote. A call that cannot be read, or words after the call, leave it an answer as before. All arms have it. `in_thought` in a row counts these turns.
2. **Jobs, version 3**: every question whose layout or order had to be guessed now says it, in both wordings: "Write one word a line." (`upper`, `field`, `firsts`, every name once), "Write one number a line." (`digits`, `above`, `common`, `only`, `sums`, `larger`), "Write one word a line, in their old order." (`select`). Found in two steps: Bonsai put commas between right words in the pilot, and in the check after that he sorted them. Then every kind of question in `confirm` was read for it.

Checked before the start: runs of the pilot that lost a command go on; runs that did not, and whose job is unchanged, come out as they did.

## The test

- `confirm`: 27 jobs, nine families with three each, 195 parts. Two seeds, 1 and 2. Arms A, B, C, D. 54 job-seeds, 216 rows; 108 runs without guard, and a run more wherever the guard would have acted.
- Jobs are dealt in turn to two machines (`--part 0/2` ryzen, `--part 1/2` yoga). All arms and both seeds of a job are on one machine.
- No job is taken out, no seed added, nothing changed on the way. If a machine fails, its rows go on where they stopped. Numbers looked at before the end decide nothing.

**Main question: does the guard bring more jobs wholly right? C - A**, seeds of a job averaged, 95 % interval from 10,000 resamplings of the 27 jobs. Beside it the pairs in which only C is right and in which only A is.

- Interval above 0: shown, for jobs of this kind.
- Interval touching 0: not shown. C is A until the guard acts, so most pairs are equal by construction, and in the pilot harm came in 3 of 18 runs of new jobs. **The test can miss a small gain.**

**Second: the wording, B - A**, the same way. **Third: D - B**, and harm in B: the pilot had none in 30 runs.

Told as well, without a claim: parts right, harm, cost, runs at the limit, exact repeats (same command and same output), and everything by family. `ledger`, `table` and `words` were in no pilot and are told apart.
