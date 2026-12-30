# Does a memory help on real work? The Oof reviews

30 December 2026, all 18 runs. Bonsai 2 9B reviews [oof-rs-nostd](../experiments/oofbox/answer-key.md) on the yoga and has to prove each fault with a command. The answer key has eight faults, A to H. Measures and the primary comparison were fixed before the first run ([README](../experiments/compaction/README.md)). First look at eight of the runs: [oof-partial](oof-partial.md).

**Short answer: no memory won, because the task was too hard for all of them.** 10 of 18 runs wrote no report. The best reports show two of eight faults. The primary comparison, the list against the model's own summary, is 3 faults against 4 over six pairs. That is no difference.

| Memory | Compact at | Reports | Faults shown | False claims | Commands repeated | Time | of it compacting |
|---|---:|---:|---:|---:|---:|---:|---:|
| own summary | 3,000 | 2 of 3 | 2 | 3 | 45 of 140 (32 %) | 40 min | 17 min |
| list, no model | 3,000 | 0 of 3 | 0 | 0 | 119 of 240 (50 %) | 33 min | 0 |
| only the request | 3,000 | 0 of 3 | 0 | 0 | 102 of 240 (43 %) | 27 min | 0 |
| own summary | 9,000 | 2 of 3 | 2 | 5 | 87 of 206 (42 %) | 25 min | 4 min |
| list, no model | 9,000 | 3 of 3 | 3 | 4 | 74 of 175 (42 %) | 23 min | 0 |
| only the request | 9,000 | 1 of 3 | 2 | 1 | 89 of 230 (39 %) | 31 min | 0 |

A fault counts when the report names it *and* the log shows it. The same fault in two reports counts twice. Found at all: A once, B three times, G five times.

## What can be said

- **With little room, only the model's own summary led to reports** (2 of 3, against 0 of 6). It costs dearly: 43 % of the time went into writing summaries. Three runs per cell are too few to call it a result.
- **With more room, the list did no worse than the summary** and cost nothing to make.
- **Remembering nothing did not clearly do worse,** and one of the two best reports is by a run that remembers nothing. So this task measures memory badly. The plan had named that possibility.
- **The list repeats most at 3,000 tokens**, every second command. It says that `main.rs` was read, but not what is in it, so the model reads it again. This fits the design in [sage-jit](sage-jit.md): keep the source in view.

## The false claims are the better find

13 false claims stand against 9 shown faults. Several are contradicted by the run's own log:

- `line 1: 464 Illegal instruction` was explained as an error in source line 464. The number is the process. The same report does it again with 470 and 482.
- Two reports say the program crashes on every start, or on the first one. Their own output shows `oof 1`.
- `9223372036854775807` gives `oof 1`, and the report calls that an overflow. It was the newline from `echo`, fault A, which it had right in front of it.

No memory policy repairs this. A check of each claim against the evidence might: change one thing, predict what comes out, look.

## Graded a second time

GLM (glm-5.3-flash) graded the eight reports from the logs, in a new random order, without names and without the first grades. The same real faults in **6 of 8**.

| Report | First grade | GLM | |
|---|---|---|---|
| `list-12288-3` | G | B, G | It describes the unreadable file, but not that the program makes it. A matter of strictness |
| `forget-12288-1` | A, G | none | G: it shows two crashes without naming the cause, again strictness. **A stands:** GLM saw no output for `echo "abc"`, because the log prepared for it left out lines that had appeared before. The full log has `oof 1` |

With GLM's reading, corrected for A, it is own 4, list 4, only the request 1. **The conclusion stays: the list and the own summary do equally well.** GLM counts 16 false claims, the first grader 13.

## Weak spots, to attack first

- **The grading was not fully blind.** The grader had seen the length of five reports next to their names before, and the 18th report was graded with its name known. The other seven grades were written down before the names were matched (`grades.json`, `order.json`). A second, blind grading is above.
- Strict grading: a fault named but not shown does not count (A and F in one report, C in another). Report `list-12288-3` describes the crash of fault B, but not that the program itself makes the file unreadable, and got no point for B.
- Three runs per cell, one program, one model, no fixed seeds.
- The own summaries grow to about 5,000 tokens, the list is held to 2,500 characters at 3,000 tokens. The policies do not have the same room.
- The limits of 80 requests and 15 minutes decide much: every run without a report ended on one of them.

Raw runs: `evidence/compaction/oof/runs.tar.xz`, numbers: `table.json`.
