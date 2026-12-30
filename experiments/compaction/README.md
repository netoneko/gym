# Does the meaning survive compaction?

`survive.py OUT.jsonl SEED ...`: a scripted maintenance job (`story.py`, no model takes part) hides eight facts in tool output, then about 5,000 tokens of ordinary work come before each compaction. After 1, 2, 4 and 8 compactions the 9B is asked for every fact in a side copy.
Kinds: an exact number, a path, a rule from the notes, a program that failed, a module whose tests pass, one whose tests fail, a version that changes in the second stretch, and a fact that was never there (right answer: unknown).

Fixed before the run, 30 December 2026: arms `own` (meow as it is), `form` (headed notes that are carried on, asked for again if broken), `plain` (no model, one line per command), `forget` (only the request). Seeds 1 to 6; `dev1` was the trial.
Main measure: right answers out of 8 kinds at depth 8, `form` and `plain` against `own`, per story. Also: made-up and outdated answers, and what the notes cost in tokens and seconds.
The headings of `form` resemble the kinds of facts asked for, so a win here is no proof for real work: that needs live tasks.
