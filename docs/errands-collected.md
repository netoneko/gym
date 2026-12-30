# Errands collection, 30 December 2026

**54 attempts on 12 tasks: 22 right, 13 partly right, 4 wrong, 15 with no answer and 0 void.**
Seven tasks were solved at least once. Four full rounds ran, followed by six tasks in round five.
The model started at 06:30 and the last attempt finished at 10:37 local time. No attempt started after 10:30.

| Task | Level | Right | Partly | Wrong | No answer | Calls with no new lines |
|---|---|---:|---:|---:|---:|---:|
| pigeon | Easy | 0 | 0 | 1 | 4 | 241/295 |
| html4 | Easy | 2 | 0 | 0 | 3 | 168/229 |
| iceland | Easy | 2 | 1 | 0 | 1 | 35/107 |
| preferences | Easy | 4 | 0 | 0 | 0 | 3/13 |
| catalog | Medium | 0 | 1 | 1 | 3 | 76/197 |
| iris | Medium | 0 | 5 | 0 | 0 | 6/51 |
| inventory | Medium | 4 | 0 | 0 | 0 | 55/93 |
| elapsed | Medium | 0 | 4 | 0 | 0 | 35/80 |
| population | Hard | 0 | 1 | 0 | 4 | 90/222 |
| meeting | Hard | 4 | 0 | 1 | 0 | 29/104 |
| dispatch | Hard | 3 | 0 | 1 | 0 | 47/118 |
| reservations | Hard | 3 | 1 | 0 | 0 | 57/96 |

**The web is where it fails:** 4 of 29 attempts right on the six web tasks, 18 of 25 on the six that need only the box. All 15 attempts without an answer are web tasks.

An AI model wrote and graded the tasks. The tasks, criteria, fixtures and checkers were checksummed before the first attempt.
Grading used saved artifacts, source content and transcripts. Two meeting attempts left the exact file before timing out and counted as right.
A run with an incorrect deliverable could count as wrong even if it ended silently. An explicit abstention counted as no answer.
The four elapsed scripts accepted malformed HH:MM input. All five Iris attempts gave the right numbers. Four wrote comma-separated files with a TSV name. The fifth used a mirror and left the file outside the requested folder.
[Grades by attempt](../experiments/errands/collect/results.json), [preflight](../experiments/errands/collect/PREFLIGHT.md), [audited transcripts](../evidence/errands/collect/).

## What the turns showed

- **No new output was more common than the earlier 40% estimate.** 842 of 1,605 calls with a logged result brought no new nonblank line.
  Of those 842 calls, 723 reported exit 0, 82 reported exit 1 and 37 reported another nonzero status.
  This measure counts printed lines seen earlier in the same run. An empty or repeated result can still matter to the task.
- **Empty output was usually reported as exit 0, in 354 of 444 calls.** The other 90 returned nonzero. One pigeon attempt sent the exact same pipeline 58 times.
  For its 57 logged results, every one was empty with exit 0. The last command of the pipeline was `head`.
- **The increase after compaction was small and inconsistent.** There were 57 compactions and 53 with usable tool turns on both sides.
  The first observed tool turn after compaction brought new lines in 34 of 53 pairs, compared with 30 of 53 just before.
  Line counts rose in 22 pairs, fell in 21 and tied in 10. The median stayed at one line. The eight older runs' pattern did not clearly hold.
- **Repeated calls were often close in wording.** Of 1,569 tool turns with an earlier tool turn to compare, 772 shared at least 80% of their combined distinct words with their closest earlier turn. In 431 the word sets matched.
  The median overlap was 0.79. The comparison groups calls within each turn and ignores word order.
- **Right runs had fewer calls with no new lines.** There were 177 of 407 in right runs, 71 of 225 in partly right runs, 100 of 175 in wrong runs and 494 of 798 in runs with no answer.
  Similar wording was common in both right and wrong runs, with 192 of 387 and 83 of 172 comparisons at or above 0.80.
  Right runs include easy file repairs, and the wrong group is only four attempts. These differences are descriptive.

## Links and evidence

- One catalog reply supplied two made-up IDs after connection refusals and built URLs from them. Another copied a real search result for a part-one variant, followed its author key, then claimed both HTML links were verified even though the work page asked for human verification.
  A different attempt saw the canonical work in search output and stopped without answering.
- One pigeon attempt latched onto RFC 1123. Its compaction summary called that the original UDP specification even though the fetched page had a different title.
  It eventually reported the pigeon RFC as folklore. The address it gave was real, but led to the wrong document.
- In three HTML attempts, guessed draft or recommendation paths led to empty output, errors or more path guesses, without an answer.
  The two successful attempts found the dated heading and the DTDs. The successful population artifact used both data series in the log, but its reply linked to the World Bank home page and general indicator.

## Run record and limits

There were 1,716 logged model requests, including 57 summaries, and 1,659 turn rows from `experiments/telemetry/turns.py`.
Of 1,659 tool calls, 54 had no result in a usable turn request and were excluded from the output comparisons.
Eight attempts hit the wall-time limit and ten logged the request cap. Recorded wall time summed to about 4 hours 8 minutes. Energy and cost were not metered.
The server returned ready on every health check after collection began. The six unstarted slots in round five were beyond the start cutoff.
[Invocation ledger and frozen settings](runs/20261230-errands-collect.md).

The full turn rows, raw logs and retained `testbed`, `root` and `log` trees are in the external collection directory.
The repository copies went through the errands publisher and an address and visitor-token scan.
These are repeats on 12 preflighted tasks, with uneven coverage in the final round. The task mix, network responses and model sampling limit comparisons with the older eight runs.

## Added by Claude: does the state inside the model show a wasted call?

On the **eight older runs** (development data), not on these. Every turn was replayed from its log (`experiments/telemetry/replay.py`: 354 turns, all prompt lengths equal to the run's) and the state read before and after thinking.
Question: will the coming call bring no new line (136 of 344)? Tested on the run left out, 0.5 is guessing.

| predictor | area under the curve |
|---|---:|
| log measures: likeness to earlier calls, was the last one empty, context size, thinking length, tool, turn | 0.72 |
| block 15 before thinking | 0.69 |
| block 15 after thinking | 0.70 |
| block 15, labels shifted within runs, 95th percentile | 0.57 to 0.59 |

There is a signal, but counting from the log does as well. The comparison favours the log a little: its measures include the call itself. Blocks 19, 23 and 31 were no better. Script: `experiments/telemetry/stuck.py`.
