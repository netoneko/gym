# Does the meaning survive compaction?

`survive.py OUT.jsonl SEED ...`: a scripted maintenance job (`story.py`, no model takes part) hides eight facts in tool output, then about 5,000 tokens of ordinary work come before each compaction. After 1, 2, 4 and 8 compactions the 9B is asked for every fact in a side copy.
Kinds: an exact number, a path, a rule from the notes, a program that failed, a module whose tests pass, one whose tests fail, a version that changes in the second stretch, and a fact that was never there (right answer: unknown).

Fixed before the run, 30 December 2026: arms `own` (meow as it is), `form` (headed notes that are carried on, asked for again if broken), `plain` (no model, one line per command), `forget` (only the request). Seeds 1 to 6; `dev1` was the trial.
Main measure: right answers out of 8 kinds at depth 8, `form` and `plain` against `own`, per story. Also: made-up and outdated answers, and what the notes cost in tokens and seconds.
The headings of `form` resemble the kinds of facts asked for, so a win here is no proof for real work: that needs live tasks.

## Real work: the Oof review

Fixed on 30 December 2026, after four trial runs that do not count (`oof/`). `run.sh ROOT OUT POLICY CONTEXT SEED` is one review of oof-rs-nostd d8a371e with the prompt `oofbox/agent/prove.txt`, `matrix.sh` runs all 18.

- **Compared:** `own` (meow's summary), `list` (one line per command, no model), `forget` (only the request). Contexts 4096 and 12288 with compaction at 3,000 and 9,000 tokens; the list may have 2,500 and 7,500 characters. The server always has 12,288, so 4096 is a limit on when to compact, not a hard wall.
- **Three runs per cell**, at temperature 0.7 without a fixed seed: repeats, not seeds. Each stops at 80 requests or 15 minutes.
- **First measure:** different real faults (A to H of the answer key) named in `report.md` *and* shown by a command in the log. **Then:** a report at all, false claims in it, commands sent again, requests, time, time spent compacting.
- **Primary comparison:** `list` against `own`, all six pairs together. `forget` shows whether memory matters at all: if it does as well, the task does not test memory.
- Reports are graded without their names, in random order, against the log. No report counts as 0 faults, and a run that the server or the runner broke is repeated and kept apart.
- Three runs per cell can show a large difference only. A tie is not proof of equality.

Not here yet: full context (it overflows 12,288 after about 31 requests), masking and segment summaries from the brief.
