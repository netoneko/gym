# Plan: say what is asked for before doing it (C, E, D, F)

2 January 2027, yoga's GPU. After Kirill's brief ([gym-interpretation-cedf-yoga-brief](briefs/gym-interpretation-cedf-yoga-brief.md)). Frozen before the first measured word, all stages at once: nothing of D and F is changed after C and E. Code: `experiments/interpretation`. Runs end as in [worker-protocol](worker-protocol.md). No GLM anywhere.

**Question.** In the [semantic interventions](semantic-intervention.md) most failures began with a misread request. Can a small model say in words what is asked for, can it or the other small model tell a wrong reading from a right one, and does the work then come out right?

## Cases

Every run of arm A there that was read as wrong by hand: 17 of LFM3, 16 of Bonsai, 33 in all, 23 requests, 10 failed by both. `pick.py`, from the sealed labels and the key. Block 1 is the 10 requests both failed (20 cases), then the other 13. Nobody who works or judges here is told that these once failed.

**They are chosen because they failed.** Some would come right in any second try. So every number is about these cases and says nothing about success in general.

## Arms

| Arm | Readings | Judge |
|---|---|---|
| C | one | the worker's own model, fresh context |
| E | the same one | the other small model |
| D | that one and up to two more | the worker's own model |
| F | the same set as D | the other small model |
| B | the same one as C | none |
| N | none; a blank note in the same place | none |

B is the brief's optional control: what the judging adds. **N is my addition:** "Note from the runtime: work on the request above." It shows what any change of the prompt does to cases chosen for having failed. Without it nobody could tell a better reading from a new draw.

## Stages

1. The worker writes one reading: wanted result, where, what is picked and left out, what is true at the end. No commands. It sees the request and the current directory, no files, no tools.
2. Both models judge it against the request, clause by clause: accept, reject, unsure; with a refusal one general sentence.
3. Refused: the worker writes it again, once, with that sentence. Nobody looks at it again. Unsure, or a verdict that cannot be read: the first reading stays. No usable reading: the request alone.
4. C, E and B are run.
5. The worker is shown its first reading and asked for up to two that would lead to a different result, or NONE. Exact repeats are dropped; the same in other words is kept and counted by hand.
6. Both judges see the set in one order drawn by chance, the same for both, and name the best valid one, or none, or unsure. Names one he calls invalid himself: the first he calls valid counts, else it is a refusal. All refused: written again once, as above. Unsure: the first reading. A set of one is not judged again: D is C, and F is E.
7. D, F and N are run.

**The run** sees the request and behind it, in the same message: "Note from the runtime: what the request above asks for, in other words:" and the reading. Nothing of how it came about. Fresh machine, seed 1, 0.7 / 0.8, 24,576, 300 s. What two arms would run with the same words is run once and counted for both.

**Limits.** A thought of 256 tokens everywhere, as in the runs. A reading: asked for at most 45 words, about 64 tokens; what is longer is kept up to 90 words and counted. Room after the thought: 160 tokens for a reading, 320 for the set, 256 and 448 for the two judgements. Seeds by stage: 1, 11, 21, 31, 41.

Models are loaded by turns, so that each stage of one model runs in one go: eight loads in all.

**What the smoke tests changed,** on six old requests that are not among the cases, nothing of it counted:

- The judges did not know that the current directory is /testbed, and Bonsai refused five good readings for naming it. Now they are told.
- The form for the other readings was simplified. LFM3 went on thinking aloud in the answer until the room was gone, in 3 of 6; after the change in 2 of 6. I leave it at that: an answer that does not end counts as no other reading, and D and F are then C and E. Counted.
- Some of LFM3's readings hold commands, though it is asked for none, and once it wrote that it cannot run any. They go on as they are, and are counted.

## Counted

1. **Readings**, by hand, worker and arm hidden: does it say what the request says; does a set hold at least one that does; are the others really different.
2. **Judges**: wrong ones refused, right ones accepted, unsure, unreadable; the pick, where a right one was there; what the second writing mended or spoiled.
3. **Runs**, by hand, model and arm hidden, the old grade beside it: right with a right reading and with a wrong one; where he had a right reading and did something else.
4. Tokens and seconds of every stage, loads apart; seconds per case that came right.

E against C, F against D, D against C, F against E, and each against B and N. Exact sign test; intervals by drawing requests, as the same request can be there for both models. Commands or solutions in the judges' sentences are counted by hand and not filtered.

Where a request leaves open how deep to look, both readings are right, as before. **I have read these requests and these failures already**, so my labels of the readings are not innocent, only blind for who wrote them.

**My guess (Claude).** Of the first readings 24 of 33 are right: most of these mistakes come with the command, not with the understanding. LFM3 accepts nearly everything, Bonsai refuses half of the wrong ones and some right ones. Right runs: N 7, B 11, C 11, E 12, D 11, F 12. The real gain is the reading itself, and it is small.
