# tbench harness (LFM3 on Akuma and Linux)

`run.py OUT TASKDIR MEOWDIR SERVER CONDITIONS REPS` runs each task in `TASKDIR` (`../tasks`) with the
`meow.py` agent in a bubblewrap sandbox against a llama-server at `SERVER`, grades it with the task's
`tests/test.sh`, and appends one row per task to `OUT/rows.jsonl`. Conditions: `none`, `system`, and
`system-bg<N>` (system prompt plus two-slot background compaction at N tokens).

- `meow.py` is github.com/netoneko/meow.py branch `jsonl-log` (0839c13): request log (`MEOW_LOG`),
  OpenAI-compatible endpoint, compaction, `MEOW_TOOL_MAX_CHARS`, `MEOW_MAX_REQUESTS`, and a failed turn
  retried rather than dropped (`MEOW_MAX_ERRORS`). Keep the two in step.
- For elapsed-time experiments, set `TBENCH_MAX_REQUESTS=0` to disable the Meow request cap.
  `TBENCH_TIMEOUT` still bounds wall time, and a timeout is an incomplete attempt.
- `system*.txt`: the system prompts (`TBENCH_SYSTEM_NAME` picks one; `system.txt` is the frozen prompt).
- `thermal-guard.py`: polls the yoga7 under Akuma (`smu_thermal=`, `fans_rpm=` in `/proc/power`) and kills
  the server and reboots the box past a core/SoC/skin trip. Run it beside any sustained load on the yoga.
- `cpu-norepack.sh`, `cpu-rerun.sh`, `quant-run.sh`: the invocations behind the CPU runs in `../../docs/runs/`.

The scripts were written in a scratch directory and refer to it by absolute path; run them from a copy
of this directory with the paths adjusted.
