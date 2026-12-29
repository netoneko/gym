# Goose on the Gym task suite

The December 29, 2026 matrix runs the original 16 tasks and the 34 newer tasks on the Yoga 7 Radeon 840M. Both Q4_K_M models get one attempt per task per tool split. The run rotates tool order across tasks and uses one model process at a time. [Matrix invocation](runs/20261229T124353Z-goose-task-matrix-neutral-9330.md)

| Checkpoint | SHA-256 |
|---|---|
| Ministral-3-3B-Instruct-2512-Q4_K_M | `9ed150d4367e68df0ac8e1540f6ddc65b42d0ee26378329d1ecbca60f93fc5f8` |
| LFM3-1.7B-Q4_K_M | `3793e1e6e2266919d6e015287221b41100175a98eddaba92e111aed3b05c93c4` |

The installed Goose is 1.52.0. The installed HIP server is the same setup measured in the [GPU check](gpu-local-check.md). Its source commit is unavailable from the binary. The matrix uses one 16K slot, six CPU threads, flash attention, 99 requested offload layers, no RAM prompt cache, no speculative decoding, and a slot erase before every trial. Each trial runs in a fresh Akuma box. The deadline is 60 seconds, matching the fixture profile, with no effective request cap. The model receives the same tool-neutral benchmark system text and task prompt in all tool splits.

The Bash, Bash + webfetch, and Bash + webfetch + task tools arms share a Bash tool. Task tools are session-local list and update operations. The fixtures use local files or ask for no action. The contents of setup scripts reflect the existing Gym fixtures. Grading runs in a second box against the resulting tree and last Bash output, using the Gym task's check. A completion also requires a successful Goose completion event. An abstention can count only on a no-action task and is reported separately. Elapsed time is measured around Goose, excluding setup and grading. The output directory retains each transcript, result, grader log, model command, and server stderr.

A preliminary Ministral check passed `ic-0` under all three tool sets in 4.7–5.0 seconds. The full matrix is a single pass per cell and measures this configuration on the fixed Gym suite.

The first matrix launch was stopped after noticing that the older Meow system prompt described Bash as the only tool. The scored matrix uses tool-neutral instructions for all three arms. Discard the early launch from the completion-rate comparison. [Aborted launch](runs/20261229T124243Z-goose-task-matrix-8916.md)

## Results

300 attempts finished on 2026-12-29: 50 tasks, 3 tool sets, 2 models, one attempt each. The GPU clock was capped at 2400 MHz (`smu=p:1b:960`).

| Model | Tools | Passed | Without the 4 no-action tasks | Median seconds | Mean seconds | Hit 60 s | Bash calls | Other calls |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| LFM3 1.7B | bash | 34/50 | 30/46 | 12.1 | 16.5 | 2 | 219 | 0 |
| LFM3 1.7B | bash, webfetch | 33/50 | 29/46 | 12.5 | 17.1 | 1 | 220 | 7 |
| LFM3 1.7B | bash, webfetch, tasks | 34/50 | 30/46 | 13.5 | 16.6 | 0 | 208 | 12 |
| Ministral 3 3B | bash | 27/50 | 23/46 | 4.2 | 7.9 | 1 | 83 | 0 |
| Ministral 3 3B | bash, webfetch | 28/50 | 24/46 | 4.7 | 8.8 | 2 | 99 | 0 |
| Ministral 3 3B | bash, webfetch, tasks | 27/50 | 23/46 | 5.2 | 11.0 | 2 | 126 | 0 |

- **The extra tools changed nothing measurable.** Neither model gains or loses more than one task. Ministral never called one. The tasks use local files only, so this does not show what the tools are worth where they are needed.
- **LFM3 passes more, Ministral is faster.** LFM3 passed 101 of 150 attempts, Ministral 82 of 150. Per attempt LFM3 takes about twice as long. LFM3 alone passed 45 cells, Ministral alone 26.
- **One attempt per cell.** The tool set changed the outcome of 17 tasks for LFM3 and 9 for Ministral, in both directions. Differences of a few tasks between tool sets are noise.
- `ic-1`, `ic-14` and `nl-2439` fail everywhere. In the bash attempts that were read, the answers were wrong: for example, `ic-1` asks for the text files and the model also added the `.md` file.

### Fixed during the run

- `fixture-box.py`, `matrix.py`: a task tree over 2 MB (`cat *.txt > all.txt` reading its own output) stopped the whole run. It is now a failed attempt, `oversized`.
- `fixtures.sh`: `ic-13` and `ic-20` used `touch -d "3 days ago"`, which BusyBox refuses. They now give the time in seconds.

### Interrupted launches

| Launch | What happened |
|---|---|
| 124243Z | Stopped: the system prompt described only bash. Not scored |
| 124353Z | The machine reset after 33 results. Not scored |
| 133258Z | No clock cap: the SoC reached 100.9 C and the thermal guard rebooted after 8 results. Not scored |
| 133557Z | The scored output directory. Stopped at the 2 MB error, then at the `touch` error, and resumed |
| 140225Z | Resumed. The kernel halted after 298 results: a bug in how Akuma starts a new process, since fixed (akuma `3d1bf630`) |
| 163038Z | The last 2 results, on the fixed kernel |

An attempt that was running when a launch stopped was run again from the start. The first 298 results are from akuma kernel `8774c20a`.

[Results](../evidence/goose-matrix-20261229/results.jsonl) · [Transcripts](../evidence/goose-matrix-20261229/transcripts.tar.xz)
