# Agent runs of 27 and 28 December 2026

One directory per experiment. `N-ARM.rows.jsonl` is round N of an arm, one line a task (`reward` 1 = passed); `transcripts.tar.xz` holds each task's requests and
transcript. Run by `experiments/tbench/run.py`. Yoga = Radeon 840M under Akuma; workstation = Radeon 780M under Pop!_OS.

| directory | what | arms |
|---|---|---|
| `thk1228` | yoga, LFM3, a limit on thinking (`docs/thinking-limit.md`) | none, t256, t96, by state |
| `agr1228` | yoga, LFM3, ending on another model's answer, first set of answers (`answers-first`) | t96, t96+a, t32, t32+a |
| `fix1228` | yoga, LFM3, the same with the fixed answers (`answers-fixed`) | t32, t32+b, t16+b, t96+b |
| `lin1228` | workstation, Qwen3.5-2B, Gemma 4 E2B, LFM3 | base, t32, t32+a (fixed answers) |
| `gemy1228` | yoga, Gemma 4 E2B (71 float matrices converted to Q8_0) | t32, t32+a, base; one round each |
| `runtime-ryzen` | workstation, Gemma 4 E2B: 24 recorded requests replayed (`ab.py`) | three builds/settings, two passes; only the last server log was kept |
| `youtube` | "Download the song … from YouTube" (`docs/youtube-task.md`) | Gemma, Ministral, LFM3; with and without a hint |
| `stop1228` | a time limit on commands and a prompt that says when to stop (`docs/lifecycle.md`) | old, new, limit |
| `chk1228`, `ver1228` | stopping once a change has been checked; its second version, and Ministral with and without a forced look | off, on; s0, s1, s2; v0, v1 |
| `br2213`, `br2234w`, `br2258x` | carrying on after an answer in a branch | b0, b1 |

`lin1228`: `22-lfm3.base` was stopped after 14 of 50 tasks, and builds ran on the workstation beside some rounds.
