# Plan: does a list help?

31 December 2026, written while the pilot (three other jobs, one seed) ran and before any main run. Asked for by [the grammar brief](gymvm-grammar-brief.md), 5A. Files: `experiments/lists/{jobs,run,read}.py`, frozen in `frozen.sha256`.

## Jobs

23 new ones: 4 of one part, 4 of three, 6 of seven, 9 of fourteen (or more, see "After the pilot"). A job is plain sentences, one part each. 28 kinds of small shell work, made from fixed seeds, no kind twice in a job; two jobs are chains in which each part needs the one before; three have a part that cannot be done, because its file is not there. Every part has a hidden test. Every test failed before the reference and held after it, in the sandbox.

The kinds of parts recur between jobs, so the jobs are not fully independent.

## Arms, the same jobs and seeds, stock Bonsai

| | Task tools | System text | Request |
|---|---|---|---|
| `bash` | no | says nothing of lists | plain |
| `free` | yes, list empty | make a checklist first, update it | plain |
| `given` | yes, **the list is there** | it is made; update it | plain, then the list: the same sentences |
| `text` | no | says nothing of lists | plain, then the same sentences numbered |

3 seeds. 60 turns at most, 12,288 words of context, no compaction. One job and seed runs in all arms on the same machine, in turning order.

## Measures

1. **Main:** share of parts right, `given` minus `free`, over the jobs of the two longer groups, seeds averaged first. A list helps if the 95% interval is above 0. It harms if it is below.
2. `given` minus `text`: is it the list to work with, or only saying the parts twice? `given` minus `bash`: is it worth having the tools at all?
3. Whole jobs right; turns, words, seconds; answers given with parts missing; tasks marked done that are not; one-part jobs, where a list is needless.
4. **The promise** (part A of [the older plan](plan-finish-the-sentence.md)), from the `free` runs: opening thoughts that say a list will come but do not begin with one. In how many does `task_add` follow later?

Only 1 is a test. The rest is described, with its intervals.

## What would count against lists

No difference in 1, or `text` doing as well as `given`. If nearly everything is right in all arms, the jobs are too easy and the answer is "not for work like this", not "never".
