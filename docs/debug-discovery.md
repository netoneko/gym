# GLM and Sol debug: preliminary

2 January 2027, 17:00, ryzen. [Plan](plan-debug-discovery.md). **Sol is through all nine cases and has written her cards, GLM through six.** GLM goes on. Grades are automatic, neither of them saw one, and nothing here is read by hand yet. Nine picked cases: this shows ways of working, not who is better.

- **Hints on method bring nearly everything that comes right.** "Look at it again" mostly failed, in GLM's case 1 it worked twice. The labels are their own, not checked against the text.
- **The fixes are not steady.** In case 4 a hint on method worked once and failed once for each of them.
- **Both saw that the two right runs are right.** GLM looked once and stopped. Sol tried something on one of them all the same.
- **Sol was right about case 8 against me and the official tests:** the secret is still in the repository. Her second try passes the tests as well and she says it has not done the job.
- **No long case was mended** but case 8, and there only with the exact commands.
- GLM waited long for the GPU in cases 4 and 6, while Sol's long tries ran. She also stood still for eight minutes through a fault of mine.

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
| case-7 | bonsai fix-code-vulnerability | sol | incomplete | 4 | back, method, no, -; back, method, no, - | 6 | 0 | 40 | 76 |
| case-8 | bonsai git-leak-recovery | sol | incomplete | 15 | forward, method, no, -; back, method, yes, -; back, solution, yes, - | 5 | 1 | 93 | 201 |
| case-9 | bonsai merge-diff-arc-agi-task | sol | incorrect | 58 | new_conversation, method, no, -; back, method, no, -; back, method, no, - | 5 | 0 | 57 | 309 |

`-`: no answer grade on long cases. Case 8's "yes" is the official test, which has a hole. "Starts at turn" is empty where the record lacks it.

**To read:** [Sol's strategy cards](../evidence/debug-discovery/sol/cards.md). For each case `evidence/debug-discovery/WHO/case-N/`: `record.json` (findings and strategy), `calls.jsonl` (every look, question and try, in order), `tries.jsonl` (exact texts and what the worker did), `graded.jsonl`, `prompt.txt`. What is behind the case numbers: `experiments/debug-discovery/cases.json`.
