# Oof reviews, partial: 8 of 18 runs

**All 18 runs are in: [oof-memory](oof-memory.md).**

30 December 2026, evening, for a talk with Sol. The other ten are still running on the yoga. **The reports are not graded**, and nobody should call a winner yet. Setup and measures, fixed before the runs: [experiments/compaction](../experiments/compaction/README.md). Reports and full logs: `evidence/compaction/oof-partial/` (`xzcat NAME.turns.jsonl.xz`).

Names are memory, context, repeat. `own`: the 9B's own summary; `list`: one line per command, no model; `forget`: only the request.

| run | requests | min | compactions | s compacting | same command again | compactions right after each other | report words |
|---|---:|---:|---:|---:|---:|---:|---:|
| forget-12288-1 | 77 | 8 | 2 | 0 | 34 of 76 | 0 | 477 |
| forget-4096-1 | 80 | 7 | 10 | 0 | 38 of 80 | 0 | none |
| forget-4096-2 | 80 | 12 | 10 | 0 | 36 of 80 | 0 | none |
| list-12288-1 | 42 | 5 | 1 | 0 | 13 of 41 | 0 | 398 |
| list-4096-1 | 80 | 11 | 21 | 0 | 38 of 80 | 3 | none |
| list-4096-2 | 80 | 11 | 20 | 0 | 42 of 80 | 2 | none |
| own-12288-1 | 56 | 6 | 1 | 40 | 16 of 55 | 0 | 371 |
| own-4096-1 | 33 | 14 | 15 | 404 | 7 of 32 | 13 | 281 |

## What the logs show

- **At 12k every memory ends with a report, also `forget`.** There are only 1 or 2 compactions in such a run, so 12k hardly tests memory on this task.
- **At 4k only `own` has written a report so far** (1 of 1; `list` 0 of 2, `forget` 0 of 2).
- **At 4k the list falls into a loop.** It says that `src/main.rs` was read, not what is in it. So the model reads it again, and that fills the memory again. In 12 of 21 and 18 of 20 compactions, the very next command was `cat src/main.rs`. `forget` does the same (9 of 10).
- **`own` escapes at a price.** Its summaries are stacked, so the prompt after a compaction grew from 874 to about 5,000 tokens, over the 3,000 at which it compacts: 13 of its 15 compactions follow another within three log entries, and 404 of 843 seconds went into summaries. It also gets more room than the list (2,500 characters). **The two are not matched in size.**

## To talk over with Sol

1. The list keeps *that* something was read and drops *what it said*. Should a file that is still being worked on stay in view (the brief's Gen 1: exact spans), and who decides which one: the most re-read file, or the last one?
2. Would the same loop show up with any extractive compressor that drops code?
3. Is a re-read after compaction the cheapest live signal that memory lost something it needed? It needs no activations.
4. Must the sizes be matched, in Bonsai's tokens, before `own` and `list` can be compared at 4k?

The running set stays as it was fixed. Any change is a new arm, after all 18 are graded.
