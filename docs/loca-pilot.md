# Gym-adapted LOCA-bench, pilot with full tool definitions (1 January 2027)

Plan: [plan-loca.md](plan-loca.md). Not official LOCA-bench scores. Full definitions of all tools in the prompt, ten minutes, 50 turns, raw history, yoga. Evidence with every turn: `evidence/loca/pilot.jsonl`. Three families and one seed: this shows how runs go, and not an effect.

**No run is right, at either context.**

| Load | Task | Context | End | Turns | Seconds | Highest context |
|---|---|---:|---|---:|---:|---:|
| 8K | ABTesting | 16K | out of turns | 50 | 262 | 14,424 |
| 8K | ABTesting | 24K | claimed done, wrong | 17 | 233 | 13,974 |
| 8K | SetConfCrDdl | 16K | context full | 6 | 148 | 16,384 |
| 8K | SetConfCrDdl | 24K | context full | 13 | 376 | 24,009 |
| 8K | CanvasListTest | 16K | context full | 7 | 115 | 15,782 |
| 8K | CanvasListTest | 24K | context full | 26 | 278 | 24,006 |
| 16K | ABTesting | 16K | context full | 7 | 97 | 9,407 |
| 16K | ABTesting | 24K | claimed done, wrong | 15 | 311 | 21,507 |
| 16K | SetConfCrDdl | 16K | context full | 5 | 118 | 15,337 |
| 16K | SetConfCrDdl | 24K | context full | 6 | 168 | 22,076 |
| 16K | CanvasListTest | 16K | context full | 2 | 79 | 12,401 |
| 16K | CanvasListTest | 24K | context full | 11 | 198 | 24,159 |

## What can be seen

- **Context ends most runs:** 9 of 12. None reached ten minutes.
- **24K lets him go on for longer** in all pairs but ABTesting at 8K, where the 16K run circled through its 50 turns. In ABTesting both 24K runs came as far as a claim and no 16K run did. Both claims were wrong.
- **One answer can be the whole problem.** At 16K load the Canvas dashboard is 7,207 tokens: with 16K he is out after two turns. In SetConfCrDdl one call to list mail brought about 7,000 tokens at either load. In ABTesting at 16K load one query would have taken the context to 27,043, which does not fit into 24K either.
- **Circling has nothing to do with room:** the 50-turn run made 34 calls that it had made before.

## What the runs show when read

- **SetConfCrDdl, 8K load:** both runs are word for word the same through the mail. With 16K the room ends there, before one entry is written. With 24K he enters all four conferences with the right final deadlines, and then he adds the last one three more times until the context is full. His entries are at the deadline itself; they must be three hours before. That is written in a note in the workspace, and the request points there. He searched the mail for the word "workspace" and did not open the folder in any of the four runs of this family. So the room brought him to the work, and the work was wrong because of something he had not read.
- **ABTesting, 8K load, 24K:** his overall rates, 73.18 % and 73.82 %, are the right ones, and so is the bucket. The table has rows named A and B in place of the ten scenarios, and the overall row has one number in place of two.
- **ABTesting, 16K load, 24K:** he looked at one of 15 tables and reported it as the whole. After a list of 240 time windows that he did not need there was little room left.

## Next

The same twelve runs with one line per tool and `describe_tool` ([plan-loca-list.md](plan-loca-list.md)), which gives back 5,000 to 10,000 tokens. It does not help against a single answer that is too large.
