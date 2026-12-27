# Ministral first, LFM3 if it fails (2026-12-27)

16 short agent tasks on the Radeon 840M: 8 rounds of Ministral 3 3B Instruct, 4 of LFM3-1.7B on the GPU, 2 on the CPU, all Q4_K_M. The
runs span several kernel builds. How they were run: [`lfm3-gpu-840m.md`](lfm3-gpu-840m.md).

**In short.** The two models fail on different tasks, so together they could solve about 15 of 16. That needs something that knows when
Ministral was wrong, and LFM3 is not that something.

## What a perfect check would give

An estimate from the recorded runs, not a run of the combination. "Perfect" means the task's own test decides.

| | solved of 16 | s for the 16 | passed an hour | passed a Wh |
|---|---:|---:|---:|---:|
| Ministral alone | 12.1 | 50 | 882 | 39.0 |
| LFM3 alone, GPU | 13.3 | 201 | 237 | 8.1 |
| LFM3 alone, CPU | 14.0 | 287 | 175 | 5.9 |
| Ministral, at most 3 requests, then LFM3 on the GPU | 15.1 | 108 | 503 | 18.7 |
| Ministral, at most 4 requests, then LFM3 on the CPU | 16.0 | 158 | 365 | 13.1 |

One process owns the GPU at a time, so the fourth row also needs both models in one process or a swap, which is not counted.

## Where they fail

| task | Ministral | LFM3, GPU | what Ministral does |
|---|---:|---:|---|
| ic-0 | 8/8 | 0/4 | |
| ic-19 | 8/8 | 1/4 | |
| ic-12 rename .txt to .md | 0/8 | 4/4 | renames nothing and reports success; one attempt went on to `rm` the files |
| ic-14 list subdirectories | 0/8 | 1/4 | lists a plain file too |
| nl-292 md5 of a string | 0/8 | 4/4 | `echo` without `-n` hashes the newline |
| nl-905 count non-blank lines | 2/8 | 3/4 | counts all lines, or lines that hold only blanks |

Ministral's failures are the same few habits every time. That makes them a target for training, more than for a second model.

## Noticing a failure

- **Length.** All 97 passes took at most 3 requests. The 4 runs that took more all failed. Stopping at 3 costs nothing here and ends the loops
  that reach the limit of 20, but it catches only 4 of 31 failures: the rest are short and confident.
- **LFM3, yes or no at once.** 0.27 s a check over 128 graded answers: it accepts nearly all of them. At its best threshold it caught 1 of 31.
- **LFM3 with thinking, up to 600 tokens.** 8.1 s a check. It said no to 3 of 31 failures and to 10 of 97 good answers. 68 of the 128 had no
  verdict within the limit, so a longer limit might do better, but doing the task takes LFM3 about 12 s.

Not tried: Ministral or a larger model as the judge, checks written per kind of task, and training on the four habits above.
The judge is [`experiments/cascade/judge.py`](../experiments/cascade/judge.py).
