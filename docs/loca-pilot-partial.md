# Gym-adapted LOCA-bench, pilot: 11 of 12 runs (1 January 2027, 13:39)

Plan: [plan-loca.md](plan-loca.md). Not official LOCA-bench scores. Full definitions of all tools in the prompt, ten minutes, 50 turns, raw history, yoga. Evidence with every turn: `evidence/loca/pilot-partial.jsonl`. Three families and one seed: this shows how runs go, and not an effect.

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
| 16K | CanvasListTest | 16K | not finished | | | |
| 16K | CanvasListTest | 24K | context full | 11 | 198 | 24,159 |

## What can be seen

- **Context ends most runs:** 8 of 11. None reached ten minutes.
- **24K lets him go on for longer** in all pairs but ABTesting at 8K, where the 16K run circled through its 50 turns. In ABTesting both 24K runs came as far as a claim and no 16K run did. Both claims were wrong.
- **One answer can be the whole problem.** In SetConfCrDdl one call to list mail brought about 7,000 tokens at either load. In ABTesting at 16K load one query would have taken the context to 27,043, which does not fit into 24K either.
- **Circling has nothing to do with room:** the 50-turn run made 34 calls that it had made before.

## Next

The same twelve runs with one line per tool and `describe_tool` ([plan-loca-list.md](plan-loca-list.md)), which gives back 5,000 to 10,000 tokens. It does not help against a single answer that is too large.
