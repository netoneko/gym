# Compaction with the 9B: what survives

30 December 2026, for the [study brief](briefs/compaction-study-20261230.md). Ternary-Bonsai-2-9B Q2_0 on the yoga. In progress: this is the semantic test (section 6) on made-up stories; Oof and Dask follow.

**One summary loses about 40 % of the facts. The next seven lose almost nothing more. A list written without any model kept as much as the model's own notes, and invented nothing.**

Six scripted stories, 8 questions each, about 5,000 tokens of new work before every compaction. With the full history in view the model answered 48 of 48. Method and rules were fixed before the run: [experiments/compaction](../experiments/compaction/README.md), table by `table.py`, raw answers in `evidence/compaction/survive-1.tar.xz`.

| Right answers of 48 after | 1 | 2 | 4 | 8 compactions | per compaction | size after 8 |
|---|---:|---:|---:|---:|---:|---:|
| `own`: meow's summaries as they are | 29 | 27 | 23 | 28 | 41 s | 9,100 characters |
| `form`: headed notes, rewritten each time | 27 | 28 | 25 | 23 | 41 s | 1,700 characters |
| `plain`: one line per command, no model | 27 | 33 | 31 | 31 | 0 s | 9,500 characters |
| `forget`: only the request | 6 | 6 | 6 | 6 | 0 s | 0 |

- 6 of 48 are free: the question about something that was never there, where "unknown" is right.
- **The differences between the three are too small for six stories.** Per story after 8: own 4 5 6 5 4 4, form 5 5 6 2 1 4, plain 6 6 5 5 4 5. That `plain` is not worse is the finding, and it costs no model time.
- **They lose different things.** The model's own summary never kept the port number or the rule not to touch a directory (0 of 6 each, at every depth) and kept the snapshot's path in 5 of 6. `plain` kept every test result and the changed version, and lost what stood in the middle of an output.
- **Asked, it mostly admits not knowing.** Wrong or outdated answers were 0 for `own` and `plain`.
- **Its notes do lie.** No test is ever fixed in these stories. In at least three of six, the final `form` notes say "Fixed test_..."; story 1 adds "All remaining tests pass". `own` claims fixes in fewer. The "rule" about the state of tests is thus the most dangerous part: DONE is filled with work nobody did.
- **Notes that are rewritten can collapse.** In story 5 `form` went from 7 right to 1; at the fifth compaction the notes shrank from 1,259 to 418 characters.
- meow's summaries are stacked, not replaced, and 21 of 48 were broken (nearly always cut at 400 tokens). Stacking hides the damage, at the price of growing: 9,100 characters after 8.

Limits: stories by script, one sampling run per story, questions in the same style as the stories; `plain` was written by the author of the stories. Whether any of this changes finished work is not shown here.
