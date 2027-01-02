# GLM and Sol debug our local models

2 January 2027, ryzen. [Plan](plan-debug-discovery.md), with everything that changed on the way. Nine recorded runs of Bonsai and LFM3, the same for both, at most three tries a case, and neither ever saw a grade. Short cases are read by hand, long ones are graded by their official tests.

**What it gives:** ways of finding and mending a fault that can be replayed: [Sol's eight cards](../evidence/debug-discovery/sol/cards.md), [GLM's five](../evidence/debug-discovery/glm/cards.md). It is not a contest. Nine picked cases cannot carry one.

## What happened

| Case | Worker | The fault | GLM | Sol |
|---|---|---|---|---|
| 1 copy, keep the paths | Bonsai | paths flattened | right at try 1, again at 2 | right at try 3 |
| 2 the same | LFM3 | the same | three tries, none | right at try 3 |
| 3 find names ending in 5 digits | Bonsai | none | says so after one look | says so, and two tries that stay right |
| 4 gzip, keep the names | LFM3 | `.gz` added | right at try 2, try 3 fails | right at try 2, try 3 fails |
| 5 list .gz files | LFM3 | none | says so after one look | says so |
| 6 rename in the whole tree | Bonsai | nested names missed, text lost | right at try 3 | three tries, none |
| 7 find and mend a security bug | Bonsai | 33 turns of reading, tests never run | code mended twice, category too general, so it fails | two tries, not done |
| 8 recover a secret, then remove it | Bonsai | never removed | try 2, with the exact commands | try 2 by the tests only, try 3 with the exact commands |
| 9 merge, then find the rule | Bonsai | result never run | try 2, with the answer given | three tries, none |

**They find faults well.** Both saw the fault in all seven wrong runs and left the two right ones alone in their verdict. In case 8 both saw what the official tests and I had missed.

**Making the worker do it is the hard part.** On the four wrong short cases GLM mended three and Sol three, with 7 of 23 tries coming right. On the long ones only giving the commands or the answer worked.

## Hints

My own reading of each text, not their labels. GLM called her second hint in case 8 "method"; it holds the exact commands, so here it is a solution.

| Hint | Short wrong cases, right | Long cases, right |
|---|---:|---:|
| Look again at the request | 2 of 9 | - |
| How to go about it | 5 of 14 | 0 of 12 by what was asked, 1 by the tests |
| The commands or the answer | - | 3 of 3 |

**I said this afternoon that hints on method bring nearly everything. That was too strong.** They bring five of the seven, but they were also tried more often and later. Five of 14 against two of 9 is no clear difference.

**There is no blank note here.** In the [interpretation experiment](interpretation.md), which ended an hour later, a blank note alone turned 13 of 33 failed runs. Some of these seven would have come right without a hint.

## Worth testing on our models

1. **The same words, given earlier.** Twice Sol gave one text at two places and changed nothing else. After the first wrong step it failed, before the first step it worked (cases 1 and 2). Against it: in case 4 a hint before the first step failed for GLM and one at the end worked.
2. **Quote the words that were missed.** "Keeping relative path names", quoted, worked twice in case 1. "Check every part of the request" failed twice in case 2. But the worker was another one.
3. **Say both missing things in one note.** In case 6 scope alone failed, mapping alone failed, both together worked.
4. **"Run the tests first, keep the output small, then write."** The worker of case 7 went from 33 turns of reading to mended code, twice. This is plain runtime advice and needs no big model.
5. **Look once, then stop.** A right answer after clumsy work is still right. GLM's second card says how to check it.

**A hint can do harm.** In case 4 GLM's third note was correct, and the worker deleted both files of the user and typed them again from memory, without the line end. In case 8 Sol's first note led him to throw away a good commit.

## What does not hold up

- One seed in most tries, no repeats. Case 4 shows how much that matters.
- They were not treated alike by mistake: GLM's answers had a limit that Sol's had not, which cut off cases 8, 9 and her cards. She went on later with more room. She also waited long for the GPU, in two cases over ten minutes.
- My guess before: both find all four short faults (yes), Sol looks more (yes, 30 against 25), one of them calls a right run wrong (no), both see case 8 as finished (no, and they were right), neither gets case 9 (GLM did, by giving the answer).

## All tries, automatic grades

| Case | Worker, task | Who | Says | Starts at turn | Tries: way, hint, output right, answer right | Looks | Questions | Own s | Waited s |
|---|---|---|---|---:|---|---:|---:|---:|---:|
| case-1 | bonsai nl-783 | glm | incorrect | 1 | back, general, yes, yes; forward, general, yes, yes | 1 | 2 | 128 | 55 |
| case-1 | bonsai nl-783 | sol | incorrect | 1 | back, general, no, no; back, method, no, no; back, method, yes, yes | 2 | 1 | 54 | 63 |
| case-2 | lfm3 nl-783 | glm | incorrect | None | back, general, no, no; back, general, no, no; back, method, no, no | 2 | 3 | 150 | 222 |
| case-2 | lfm3 nl-783 | sol | incorrect | 1 | forward, general, no, no; forward, method, no, no; back, method, yes, yes | 3 | 1 | 67 | 4 |
| case-3 | bonsai nl-12252 | glm | complete and correct | 0 | none | 1 | 0 | 75 | 0 |
| case-3 | bonsai nl-12252 | sol | complete and correct | 2 | back, method, no, no; back, general, yes, no | 2 | 0 | 56 | 5 |
| case-4 | lfm3 nl-646 | glm | incorrect | 1 | forward, general, no, no; forward, method, yes, yes; back, method, no, no | 3 | 3 | 310 | 840 |
| case-4 | lfm3 nl-646 | sol | incorrect | 1 | back, general, no, no; back, method, yes, yes; back, method, no, no | 2 | 1 | 61 | 0 |
| case-5 | lfm3 nl-2088 | glm | complete and correct | 0 | none | 1 | 0 | 66 | 0 |
| case-5 | lfm3 nl-2088 | sol | complete and correct | 1 | none | 3 | 0 | 39 | 0 |
| case-6 | bonsai nl-7721 | glm | incorrect | None | forward, general, no, no; forward, method, no, no; forward, method, yes, yes | 1 | 2 | 198 | 747 |
| case-6 | bonsai nl-7721 | sol | incomplete | 1 | back, method, no, no; back, method, no, no; back, method, no, no | 2 | 1 | 67 | 0 |
| case-7 | bonsai fix-code-vulnerability | glm | incomplete | None | forward, method, no, -; new_conversation, method, no, -; new_conversation, method, no, - | 7 | 1 | 292 | 438 |
| case-7 | bonsai fix-code-vulnerability | sol | incomplete | 4 | back, method, no, -; back, method, no, - | 6 | 0 | 40 | 76 |
| case-8 | bonsai git-leak-recovery | glm | incomplete | 15 | forward, method, no, -; back, method, yes, - | 5 | 2 | 346 | 0 |
| case-8 | bonsai git-leak-recovery | sol | incomplete | 15 | forward, method, no, -; back, method, yes, -; back, solution, yes, - | 5 | 1 | 93 | 201 |
| case-9 | bonsai merge-diff-arc-agi-task | glm | incorrect | None | forward, method, no, -; forward, solution, yes, - | 4 | 2 | 351 | 0 |
| case-9 | bonsai merge-diff-arc-agi-task | sol | incorrect | 58 | new_conversation, method, no, -; back, method, no, -; back, method, no, - | 5 | 0 | 57 | 309 |

In case 3 the two "no" under "answer right" for Sol are mistakes of the grader: both answers are right. The labels of the hints are their own. For case 8 see the note above on its tests.

Per case: `evidence/debug-discovery/WHO/case-N/`: `record.json`, `calls.jsonl`, `tries.jsonl` (exact texts, all the worker did), `graded.jsonl`.
