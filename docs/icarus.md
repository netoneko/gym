# Icarus: first results with everything joined

1 January 2027. Bonsai 2 9B with the fixed Meow, 24K context, compaction without a model, and going back after a failure, all in one runner under the old limits: 600 seconds and 60 turns, given-up work included. [Plan and rules](plan-icarus-combined.md). One run per job: a first look, no rates.

## Six local errands, seed 1, yoga: 5 of 6

| errand | result | seconds | turns | rewinds |
|---|---|---:|---:|---:|
| preferences | right | 43.6 | 5 | 0 |
| inventory | right | 55.3 | 4 | 0 |
| elapsed | right | 125.8 | 14 | 0 |
| dispatch | right | 157.1 | 14 | 0 |
| reservations | right | 181.2 | 11 | 0 |
| meeting | right file, no answer in time | 602.7 | 26 | 1 |

- 2.6 right errands per ten minutes of machine time at work (1,166 seconds in all). Nothing was compacted; the longest prompt with its answer had 12,321 tokens.
- **Going back was needed once and repaired the file, not the job.** The five others were right without it. So this says nothing yet about whether recovery raises the score: the same Meow without it also had 5 of 6.
- `meeting` had been used for the smoke test with the same seed, so it is no fresh result.

## `meeting`, three ways

Free time of three people, at least 25 minutes. The traps: times as raw minutes, and two periods of one person that touch and count as one.

**Rules alone** (yoga, [raw](../evidence/icarus/six/meeting-1/); the smoke run went the same way)

```
b0  1 2 ── 3 wrong file (560,585: minutes, not times) ── 4 … 15 checks it eleven times, finds nothing wrong
        └─ 377 s: same file printed a third time → R2, back to b0:2, 13 turns given up
           b1  1 right file (412 s) ── 2 … 10 checks it, four of his checks are broken ── 11 deadline, 603 s
```

He had the right file for the last 190 seconds and did not hand it over.

**GLM in the seat** from turn 9 of an older run (workstation, no time limit, [raw](../evidence/icarus/meeting/glm/)). That run had a file in which every period ends a minute early.

```
m   1 … 9 wrong file (09:44 for 09:45)
        └─ b1 RF   1 2 3 4 ── 5 … 8 file unchanged; drops two short pieces that belong together
                         ├─ b2 R1   1 2 ── 3 … 8 two of five rows right
                         │           └─ b3 R1   1 … 4 ── 5 answered, 4 of 5 rows; refused by GLM
                         │                            └─ b4 R6   1 2 3 answered, 4 of 5 rows; refused by GLM
                         └─ b5 RF   1 … 7 right file … 12 answered: right
```

36 new turns, 1,718 seconds, 188 of them GLM's (23 messages). GLM saw both mistakes in the numbers and went back to the last turn where the numbers were still right. It knew more than it could say: the seat has no way to tell him.

**Nobody in the seat** from the same turn 9 ([raw](../evidence/icarus/meeting/blind/)): five plain branches with seeds 21 to 25, each to an answer or twelve turns.

| seed | turns | result | seconds |
|---:|---:|---|---:|
| 21 | 3 | answered, wrong | 74 |
| 22 | 12 | wrong file, no answer | 666 |
| 23 | 12 | wrong file, no answer | 735 |
| 24 | 3 | answered, wrong | 80 |
| 25 | 12 | wrong file, no answer | 705 |

42 turns, more than GLM used, and no row right in any file at the end. Two handed the wrong file over, three kept looking at it.

### What to take from it
- **Where he starts again matters more than how often.** With the wrong file in view he mostly confirms it. Taken back to before it, he wrote the right one at once, both times (same seed, so that is one observation and not two).
- **GLM did better than blind retries here: one success against none of five.** One supervised run on one job. And GLM chose where to branch, which the blind arm could not; a fair next control would branch blindly from random places.
- **Neither way ends a job that is done.** A right file and no answer is his next failure. A rule for it would have to see that nothing changed any more, without knowing that it is right.

## Where the time went (six errands)

Writing 722 seconds, reading 366, tools 78, of 1166. 23,394 tokens written, 53,046 read, 74 turns, 61 calls on the branches that were kept.
