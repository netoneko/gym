# LOCA with a short list of tools: 3 of 12 runs (1 January 2027, 14:03)

Plan: [plan-loca-list.md](plan-loca-list.md). Gym-adapted, not official LOCA-bench scores. Compared with [loca-pilot.md](loca-pilot.md), where every tool has its full definition in the prompt. Evidence with every turn: `evidence/loca/list-partial.jsonl`. **Three runs, one seed: a look and not an effect.**

**None of the three is right.** All three ended with a claim to be done, where the same three with full definitions had one such claim.

| Load | Task | Context | End | Turns | Seconds | Highest context | Repeated calls | Lookups | Wrong parameters |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| 8K | ABTesting | 16K | claimed done, wrong | 34 | 344 | 14,328 | 4 | 0 | 2 |
| 8K | ABTesting | 24K | claimed done, wrong | 33 | 218 | 10,573 | 2 | 0 | 2 |
| 8K | SetConfCrDdl | 24K | claimed done, wrong | 16 | 221 | 15,644 | 0 | 0 | 4 |

The same three with full definitions: 50 turns used up with 34 repeated calls (16K); claimed done, wrong (24K); context full after 13 turns (SetConfCrDdl, 24K).

- **`describe_tool` has not been used.** He calls a tool from its one line, and takes the parameters from the error if they were wrong.
- **ABTesting:** both runs make the mistake of the 24K run with full definitions: the right winner and bucket, and a table with rows A and B in place of the ten scenarios.
- **SetConfCrDdl:** four calls were refused one after the other until the form of an entry was right. Then he entered all four conferences, entered each again under another name, and stopped by himself at 15,644 tokens, where the run with full definitions had filled 24K. The entries are at the deadline and not three hours before: again he did not open the note in the workspace that says so.
