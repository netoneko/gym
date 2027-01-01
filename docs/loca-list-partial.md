# LOCA with a short list of tools: 8 of 12 runs (1 January 2027, 14:31)

Plan: [plan-loca-list.md](plan-loca-list.md). Gym-adapted, not official LOCA-bench scores. Compared with [loca-pilot.md](loca-pilot.md), where every tool has its full definition in the prompt. Evidence with every turn: `evidence/loca/list-partial.jsonl`. **Three families, one seed: a look and not an effect.**

**None of the eight is right, but seven came to an end of their own.** With full definitions two of the same eight did.

| Load | Task | Context | End | Turns | Seconds | Highest context | Repeated calls | Lookups | Wrong parameters |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| 16K | ABTesting | 16K | context | 40 | 380 | 16,384 | 2 | 1 | 5 |
| 16K | ABTesting | 24K | claimed done, wrong | 36 | 369 | 16,053 | 3 | 1 | 3 |
| 8K | ABTesting | 16K | claimed done, wrong | 34 | 344 | 14,328 | 4 | 0 | 2 |
| 8K | ABTesting | 24K | claimed done, wrong | 33 | 218 | 10,573 | 2 | 0 | 2 |
| 8K | CanvasListTest | 16K | claimed done, wrong | 23 | 236 | 14,582 | 2 | 0 | 0 |
| 8K | CanvasListTest | 24K | claimed done, wrong | 23 | 234 | 14,582 | 2 | 0 | 0 |
| 8K | SetConfCrDdl | 16K | claimed done, wrong | 12 | 225 | 14,832 | 0 | 0 | 4 |
| 8K | SetConfCrDdl | 24K | claimed done, wrong | 16 | 221 | 15,644 | 0 | 0 | 4 |

How the same runs ended with full definitions:

| Load | Task | 16K full | 16K list | 24K full | 24K list |
|---|---|---|---|---|---|
| 8K | ABTesting | out of turns | claimed, wrong | claimed, wrong | claimed, wrong |
| 8K | SetConfCrDdl | context full | claimed, wrong | context full | claimed, wrong |
| 8K | CanvasListTest | context full | claimed, wrong by one row | context full | claimed, wrong by one row |
| 16K | ABTesting | context full | context full | claimed, wrong | claimed, wrong |

- **At 8K load the short list does what 24K was to do.** No run there went above 15,644 tokens. Whether 24K adds something on top can only show at 16K load.
- **CanvasListTest:** the table of quizzes is right in every field, at both contexts. The table of assignments has one row, a homework that had been handed in already. He did not look at what was handed in.
- **SetConfCrDdl:** the entries are at the deadline and not three hours before. The note that says so is in the workspace, and he did not open it.
- **ABTesting, 8K load:** the right winner and bucket, and a table with rows A and B in place of the ten scenarios.
- **`describe_tool`** was used once in each of the two runs at 16K load, and not at all at 8K. Mostly he calls a tool from its one line and takes the parameters from the error.
