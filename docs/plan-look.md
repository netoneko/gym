# Plan: does looking at each result help?

**Done: [look.md](look.md). The answer is no.**

31 December 2026, written while the pilot (three other jobs, one seed) ran and before any main run. The question comes from [lists.md](lists.md): of 17 chain runs with the wrong command one came through, and that one had printed the file after the step. Files: `experiments/look/{look_jobs,look,look_read}.py`, frozen in `frozen.sha256`.

## Jobs

14 new ones. Eleven chains of 8 parts, each part needing the file of the one before, drawn from ten kinds of step. Three mixed jobs of 14 parts that do not need each other, of the kinds used before. Every part has a hidden test that failed before the reference and held after it.

## Arms: the same jobs and seeds, stock Bonsai, only bash

One sentence of the system text differs.

| | Sentence |
|---|---|
| `plain` | none |
| `care` | work carefully, take the request literally, do every step exactly as asked |
| `look` | after each step, print the file and compare it with what was asked, before the next |
| `expect` | before each step, write down the exact lines the file should hold; then do it, print it and compare |

`care` is the control: if it does as well as `expect`, any reminder helps.

3 seeds, 100 turns at most, 1,024 words an answer, 12,288 words of context. A job and seed runs in all arms on the same machine, in turning order. Seed by seed, so that a broken-off run still has whole seeds.

## Measures

1. **Main:** share of parts right, `expect` minus `care`, over all 14 jobs, seeds averaged first. Expecting helps if the 95% interval is above 0, harms if below.
2. Described, not tested: the other pairs, chains and mixed jobs apart, whole jobs right, turns, words, seconds.
3. How it works, chains only: how often a file is printed after it was made; how many parts were wrong at the first writing; how many of those were right at the end. A file printed at the very end with all the others counts as printed too.

## What would count against it

No difference in 1. A gain over `plain` that `care` has too.

## Changed after the pilots, before the main run

Two pilots on the same three jobs, one seed, not used again (`evidence/look/pilot{,2}.txt`).

- One sentence could be read in two ways ("write the line 5 and below it the lines of X": from line 5 on) and was right in 0 of 8. Reworded.
- Bonsai prints its files without being told: 16 of 16 in every arm. So "look" asks for what it does already. In the first pilot, of 11 parts that were wrong at first in `plain`, 3 were mended: it looks and does not see. The arm `end` was therefore replaced by `expect`, which gives it something to compare with, and `expect` minus `care` became the test.
- The mixed jobs came out nearly all right in every arm: three instead of five, and two chains more.
- `expect` had all parts right in the second pilot. With three jobs and one seed, that says nothing yet.
