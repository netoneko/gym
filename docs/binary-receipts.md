# Reading a receipt before it is there: nothing to gain on these jobs (31 December)

[Brief](briefs/binary-receipts-brief.md): two known receipts, `OK` and `FAILED`, both read while the command runs. What can be saved is at most the time the command runs, and at most the time the receipt takes to read. Both were measured on ryzen before anything was built (`experiments/dogfood/overlap.py`, `evidence/binary/overlap-ryzen.txt`).

| | |
|---|---:|
| A command, in the sandbox (183 from 10 recorded runs by lot) | median **0.016 s**, longest 0.032 s |
| Reading `OK` or `FAILED` with its marks, 17 tokens | **0.27 s** |
| Reading today's receipt of a silent command, 21 tokens | 0.28 s |
| Reading one with five lines, 40 tokens | 0.36 s |
| The model's time for a whole turn, 132 recorded chains | median 3.9 s |

- **At best 0.016 s of a 3.9 s turn, 0.4%**, before any cost of forking and choosing.
- **With slow commands too it stays small**: never more than 0.27 s a call. That is 6% of a turn if the command takes as long as the reading, and less for every command that is faster or slower.
- **The short receipt itself saves nothing to speak of**: 17 tokens against 21 for a silent command, 0.003 s. Against five lines it saves 0.09 s, and a second call to read the log costs a turn. 2,392 of 4,010 commands printed something and ended well, so many turns would be added.
- Of the 4,010, 1,302 were silent and ended well. Their receipt is already always the same: `Exit status: 0`.

**Not done, and why.** The 72 runs, the adapter and the speculative reading: the brief says not to run them if there is no overlap. So whether binary receipts change how well Bonsai works (A against B) is **not** known. The nearest there is, `quiet` in the stopped [receipt experiment](preliminary-20261231.md), changed the receipt the other way.

**When to look again:** jobs whose commands take 0.3 s and more (builds, tests, network) on a machine that reads more slowly, or receipts that are long and known beforehand.
