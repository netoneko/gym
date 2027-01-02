# Plan: a reviewer before the first step, at the end, or both

2 January 2027, yoga's GPU. After Kirill's brief ([gym-semantic-intervention-brief](briefs/gym-semantic-intervention-brief.md)). Frozen before any of these tasks was run. Code: `experiments/semantic-intervention`.

**Question.** In [GLM's debugging](glm-debug.md) the mistake was made in the first turn in 20 of 27 cases, and one sentence of hers turned many restarts around. That was after the fact, on runs chosen because they failed. Can she see it *before* the first command runs, on tasks nobody has used? And is it her sentence that helps, or just another try?

## Experiment 1

| Arm | |
|---|---|
| A | Nobody steps in. |
| B | GLM sees the first calls before they run. If she says no, he writes that turn again with her one general instruction behind the request. |
| C | GLM sees request, calls, outputs, what changed, and the answer. If she says no, he goes on from before the turn she names, with her instruction. |
| D | Both. She is not told at the end what she said at the start. |
| E | Where B steps in: the same place, the same new seed, and a note that says nothing: "Note from the runtime: work on the request above." |

**No `done`.** It is in no tool list, no prompt and no rule of this runner. Words without a tool are the answer and end the run. A call that cannot be read ends it, as in every short-task round since nl3. `error` is not here either. Old runners are untouched. `test_run.py` checks this with a scripted worker in real machines.

**Tasks** (`battery`): 60 from NL2Bash, the next in the same shuffle, positions 507 to 659, by the same rule as before: left out is what is vague, repeats an older task, or needs more than files under the working folder (most of what is left out names a path like `/home/www`). Each passes with its solution and fails untouched. `families.tsv`, written before any run: 44 only read, 16 change something; the request says to go into folders in 33, names the top folder in 2, leaves the depth open in 14, and has none in 11. Where it is open, both readings are right.

**Models.** LFM3 1.7B Q4_K_M and Bonsai 9B Q2_0, as in [rules](rules.md): 24,576 tokens, temperature 0.7, top-p 0.8, 256 tokens of thought, 4,096 a turn, 300 s. Seed 1; 1001 for B and E; 2001 after a no at the end.

**What is shared.** The first turn is drawn once. Where GLM lets it stand, B, D and E are A, and are not run again. C is A up to its answer. What comes after she steps in is never shared, but for C and D when nothing differed before. Rows name the run they stand on, so 600 rows will be fewer runs.

**The reviewer.** `glm-5.3`, low effort, temperature 0.6, prompts in `run.py`. First look: 30 s, 1,024 tokens an answer, no commands. At the end: 60 s, 2,048, up to 4 looks into throwaway copies of the machine as it was before and as it is now. She sees no thought of his, no grade, no reference, and not that the runs are an experiment. No answer in time, or none that can be read: as if nobody were there. The service failing: one more try inside the same time.

**Her instruction** passes a filter: 240 characters, no digit, quotation mark, path, option, file name of the task or program name. She may write it again twice. If it still fails, her no is written down and nothing is done. Nobody writes one for her. The filter of glm-debug overlooked a name before a full stop; that is mended here (one of its 27 rules had got through, "basename", and it did not help).

**After a no at the end** the machine stays as it is. He goes back to before the turn she names if everything that was there then is still there with the same contents, and is told what was created since. If not, he goes on from his answer. One correction, with what is left of his 300 s.

**Order.** Three blocks of 20 tasks, all arms of both models before the next block. Inside a block: all A, then B and E in an order drawn by chance, then the corrections. So arms do not alternate run by run. Seeds fix what is drawn, so the order can only touch the seconds. GLM works beside the GPU, three reviews at a time; her seconds are added to the arm.

## What is counted

1. **Right when read by hand**, model, arm and verdicts hidden, as in rules: what he told or did. The old grade beside it.
2. Saved and spoiled against A, B also against E where she stepped in, D against B and C. Exact sign test. Intervals for the differences. Small differences stay small differences.
3. **The first calls**, all 120, read by hand without her verdict and without the outcome: does it rest on a misreading or would it do the wrong thing. Against that, her hits, misses, false alarms, and how often she was unsure.
4. Whether the turn written again differs in scope, target or method, or only in spelling.
5. Her instructions, read by hand for what gives the method or the answer away; the results with and without those.
6. Seconds and tokens of both, thrown-away work included, and seconds per right result.

All 60 stay in the count. A run out of time is a failure. A fault of ours is named, and the task run again whole.

## Experiment 2, afterwards: the same words in another place

60 more fresh tasks from further along the shuffle, both models. A nothing. B the four rules of [rules](rules.md) in the prompt, as there. C the same text as a note behind the request. D GLM picks from the four by number, or none, from the request alone; put where C puts them. Its tasks and runner are frozen in a commit of their own before it starts, while the results of experiment 1 are unread. Nothing in the rules is changed.

## My guess (Claude)

A: LFM3 35 of 60, Bonsai 45. She stops 15 first turns of LFM3 and 9 of Bonsai. B saves 5 and 3 and spoils 1 each; E saves 2 and 1. C saves more than B, 8 and 5, since she sees what came out. D is C plus one or two. First looks cost about 3 s each, looks at the end 6 s.

## What it cannot show

One seed, one reviewer, one reader, easy tasks. A loss of 1 in 60 is not visible. GLM may know NL2Bash.
