# A check before he hands it in

2 January 2027, yoga, 1 h 43 min of the two hours. [Plan](plan-stabilization.md), frozen before. Rows, receipts, and every job beside every arm: `evidence/stabilization` (`matrix.md`).

**Can Bonsai see a mistake in another run better than in his own? No.** Of 14 wrong results he refused none, with 30 seconds or with two minutes. GLM refused 12 of them and none of the 11 right ones. But a refusal is not yet a repair.

## The ten new jobs, each once

| | Right | Saved | Spoiled | Seconds on top, all ten | Seconds per right one |
|---|---:|---:|---:|---:|---:|
| First answer | **6** | | | | 119 |
| A, he checks himself | 6 | 0 | 0 | 400 | 186 |
| B, a fresh Bonsai judges | 6 | 0 | 0 | 329 | 174 |
| C, GLM judges | 6 | 0 | 0 | 183 | 150 |
| CR, C and back to before the step she names | 7 | 1 | 0 | 193 | 130 |
| *Added later:* B with 120 s and 3,072 tokens | 6 | 0 | 0 | 504 | 203 |
| *Added later:* C with 10 calls, 120 s, 4,096 tokens to correct | 7 | 1 | 0 | 340 | 151 |
| *Added later:* CR with the same | 8 | 2 | 0 | 312 | 129 |

CR means C where there was nothing to go back for. The last row meets the brief's line for a larger run, two more and none spoiled, **but only after the limits were changed with the results known, and one of its two was told the answer.** It is a reason to test, not a result.

## The judges

| | Wrong ones: no | yes | no verdict or unsure | Right ones: no | yes | no verdict |
|---|---:|---:|---:|---:|---:|---:|
| Bonsai, 30 s | 0 | 5 | 9 | 0 | 3 | 8 |
| Bonsai, 120 s | 0 | 9 | 5 | 0 | 2 | 4 of 6 |
| GLM | **12** | 1 | 1 | 0 | **11** | 0 |

- **More time turned silence into a wrong yes.** With 30 s he mostly retold the run until his tokens were gone. With 120 s the rest used up their two looks.
- **He checks the story, not the request.** For nl-9936 he looked whether the answer is what the command printed, and it is; that the command saw one of two files he did not notice. For nl-7813 he took the same check for proof as the first Bonsai had: no `foo` left. That is the same blind spot, twice.
- GLM's two: nl-10355 she called a plausible reading. nl-7813 she suspected rightly and could not prove, as the original text was gone. What a file held before would have settled it, and we have that.

## Checking himself

Known jobs, read by hand: **0 of 10 mistakes found.** Matching words counted two (fs1-58, nl-8889); both answers still say that there is nothing. One of five right ones got worse: nl-6404 now says that the lines were printed and no longer shows them. Usually he ran the same command again and was satisfied.

## From a no to a repair

Of GLM's 12: with three calls 5 repaired, with ten 7 (6 of 8 known, 1 of 4 new). Going back instead: 4, and 8.
- **Three calls were often too few by one.** In `errors` the write was the fourth.
- Or he knows what is wrong and cannot do it: in `backup` he put the file back and not its time.
- Going back does not show a gain of its own. With ten calls it repairs two that going on does not (`broken`, fs1-58), and in both GLM had written down the answer; it loses one (nl-7139). With three calls it wins one, `broken` again, and loses two (fs1-29, nl-8889).

## What weakens this

- **GLM gave answers away.** She was told not to. In fs1-58, fs1-29 and `broken` her objection holds the right output, in others the missing file. Of the repairs, `errors` and nl-7139 are among the clean ones. C is an upper bound in this sense too.
- **`failed` is graded too strictly.** The request says "names of the tests", the log says `test upload`, the grader wants `upload`. The frozen score stands. Taking both, A, C and CR each gain one there: 7, 7, 8, and with more room 8 and 9.
- In `errors`, CR with ten calls left the right file and gave no new answer, so the first, wrong sentence stands beside it.
- Twice, in known jobs, he wrote a report file nobody asked for while correcting.
- The known jobs were chosen because of how they ended. One seed, ten jobs, one reader.
- A bug in a helper for the known jobs' grader stopped nl-7800, and the five after it did not start. They ran again after the fix. The jobs, the graders of the new ones and the limits of the first round did not change; the runner got switches for the later rounds.

## My guess, before

Base 6 of 10: right. A saves 0 or 1: right. B says no to fewer than half: right, but I expected some. GLM finds most and half get repaired: right.

## What follows

1. **No second Bonsai as a judge, and no note to check himself.** Both cost time and find nothing.
2. What a judge needs is evidence he did not choose: what was there before, what changed, what the command did not look at. The runtime has that without a model. Next to try: put *that* before him, in place of "check your work".
3. Give a correction ten calls.
4. GLM as a judge is good enough to label runs with, which we have been doing by hand.
