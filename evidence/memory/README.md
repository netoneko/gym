# Meow's memory, Bonsai 9B on the yoga

- `r1`: the first round, stopped. Its tool results came one a request ([batched-results](../../docs/batched-results.md)), so it is kept to look at and not used. Arms A, E, F have one errand each, arm I three and a
  fourth that was cut off (`I-meeting-1-stopped`).
- `r2`: arm I (24K, no compaction) from the start, with that repaired. Running; the files here are what is finished.
- `NAME.jsonl`: a row for each run with its grade and its turns in short. `NAME/ARM-TASK-SEED.jsonl.xz`: every request and answer in full, as the proxy saw them.

`python3 experiments/vibe/late.py FILES` counts late results. Plan: [plan-deterministic-compaction](../../docs/plan-deterministic-compaction.md). The full logs of the file-tools smoke are in `evidence/vibe/file-tools-smoke/`.
