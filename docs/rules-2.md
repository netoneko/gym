# Rules version 2 on ten fresh jobs: no gain

1 January 2027. [Plan](plan-rules-2.md), written before. Yoga, stock Bonsai 9B, 600 s, 60 turns. Rows, receipts and tool output: `evidence/icarus/fresh`.

Version 2 is version 1 and one trigger more: five of the last six turns brought no new line, no changed file, no changed task.

| Of 20 | No recovery | Version 1 | Version 2 |
|---|---:|---:|---:|
| **Right in time** | 10 | 10 | 10 |
| Runs saved against version 1 | 0 | | **0** |
| Runs spoiled against version 1 | 0 | | 0 |
| Seconds per right answer | 577 | 545 | 552 |

Each job came out the same with both seeds: `alpine`, `hello`, `roman`, `sqlite`, `meetup` right; `traffic`, `debian`, `contacts`, `node`, `settle` wrong.

## What version 2 did
| Run | Version 1 | Version 2 |
|---|---|---|
| alpine 1 | right, 178 s | stepped in three times, right, **398 s** |
| node 1 | wrong, time | stepped in once (version 1's rule once more), wrong, time |
| node 2 | wrong, time | stepped in twice, the second time as the time ran out; wrong |
| contacts 2 | wrong | asked him whether he was done; he said yes, and it was wrong |
| sqlite 1 | right, 231 s | another course from the first turn on, the trigger never came; right, 86 s. Not to version 2's credit |

- **On `alpine` it cost 220 s and bought nothing.** It came at 75 s, while he was looking around. Looking at pages that are not there brings no new line and is still work.
- **Asking does not find a mistake he does not see.** He answered that all was well.
- **Version 1 stepped in once in 20 runs** (`settle` 1). Without it that run ran out of time; with it he answered in time with the right sums in the wrong order. Wrong both ways.

## Why recovery had little to do
Only `node` wandered, both times. Of the other eight wrong runs, five handed in or left wrong work (`traffic` 1, `contacts` 1 and 2, `settle` 1 and 2), `traffic` 2 worked for 42 turns and wrote no file, and `debian` stopped after two turns without a link, both times. No rule here looks at whether the work is right.

## The two it came from, kept apart
- **NetBSD seed 2: right, 267.7 s, 27 turns.** Version 1 had no answer after 60 turns. Version 2 stepped in once, at 135 s. Two of his three links work; the third has a doubled folder in it. The idea was made from this very run, so it shows that the trigger does what it was made for and no more.
- **`meeting` seed 1:** right file, no answer before the time was up, as with version 1. The new trigger did not come.

## A wrong assumption in the plan
"The same seed gives the same words until a rule does something" holds for the model and not for the world. In `sqlite` 1 the first `ls -la` showed another time of day, in `node` 1 a web page carried random codes; from there on he went another way. The arms are therefore not exact twins where output carries a clock or a live page. It changes no score here: `sqlite` was right and `node` wrong both ways.

## What follows
Version 2 is not taken over. In the runs where files were put back (all here), a step back also undid files; an agent in the field cannot do that. What is missing is a check of the work, not a better sense of being stuck.
