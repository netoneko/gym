# Which tools to give a small model, and Ternary-Bonsai beside them

29 December 2026. Bash alone, Python alone, a file writer, and their combinations. Thinking limit 32 tokens, at most 20 requests and 300 s a task, the
prompt adapted to the tools offered (`experiments/tbench/system-*.txt`). Rows and transcripts: `evidence/tools-20261229`.

- **literal**: 16 tasks that need an exact text in a file (quotes, `$`, backslashes, percent signs, Python source).
- **tasks50**: 50 ordinary terminal tasks.

## Passed

| literal, 3 rounds, of 48 | bash | bash+write | bash+python | bash+python+write | python | python+write |
|---|---:|---:|---:|---:|---:|---:|
| LFM3-1.7B | 31 | 34 | 33 | 25 | 31 | **35** |
| Ministral 3 3B | 17 | 30 | 19 | **32** | 20 | 29 |
| Gemma 4 E2B | 17 | 36 | 21 | **38** | 31 | 37 |

| literal, 1 round, of 16 | bash | bash+write |
|---|---:|---:|
| Bonsai 9B | 12 | 15 |
| Bonsai 27B | **16** | **16** |

| tasks50 | rounds | bash | bash+write | bash+python | bash+python+write | python | python, no import fix |
|---|---:|---:|---:|---:|---:|---:|---:|
| LFM3-1.7B, of 50 | 1 | 38 | **43** | 39 | 40 | 37 | 37 |
| Ministral 3 3B, of 150 | 3 | 83 | 79 | 82 | **85** | 69 | 78 |
| Bonsai 9B, of 50 | 1 | 40 | 38 | | | | |

"No import fix" is `python~imports`: the harness then does not add missing standard-library imports.

## Reading it

- **A file writer pays off for exact text**, a lot for Ministral and Gemma (17 to 30 and 36), little for LFM3.
- **On ordinary tasks no tool set stands out.** Ministral's spread without the Python-only arms is 79 to 85 of 150. LFM3 and Bonsai have one round, where
  a difference of a few tasks is noise.
- **Python alone is the weakest** on ordinary tasks, and adding missing imports did not help there (69 against 78 without).
- **LFM3 with all three tools is its worst literal arm** (25), though all three is the best for the other two.
- **The 27B is the only model without a literal failure.** The 9B is level with LFM3 on ordinary tasks, at five times the parameters, but needs about
  half the requests.

## Cost

Per task, median time and means; times of different machines and models do not compare directly.

| tasks50 | s | requests | tokens written |
|---|---:|---:|---:|
| LFM3 bash / bash+write | 5 / 4 | 7.0 / 5.6 | 560 / 399 |
| Ministral bash / bash+write | 1 / 2 | 2.5 / 3.0 | 109 / 176 |
| Bonsai 9B bash / bash+write (yoga) | 6 / 7 | 3.3 / 4.1 | 242 / 314 |
| Bonsai 27B bash+write, 5 tasks | 46 | 4.8 | 440 |

## Bonsai's speed on the yoga (Radeon 840M, 2400 MHz)

Decode, tok/s. The tasks above ran at 33.5 (tasks50) and 18 (literal).

| | 9B | 27B |
|---|---:|---:|
| ggml's kernel | 17.8 | 5.8 |
| better unpacking, four rows a lane | 33.5 | 10.5 |
| own kernel with rearranged weights | **40.6** | 11.2 |

The own kernel reads weights at 103-118 GB/s, 95 % of what reading alone reaches. A 9B token reads 2.26 GB, about 20 of its 24.6 ms. The other 4-5 ms
are some 900 small launches. Prefill is 147 tok/s with ggml's kernel. The 27B gains little so far because the rearranged copy does not fit beside the
original in 10 GB. A batch kernel on the rearranged weights (1.6 TMAC/s in isolation) that also removes the second copy is in progress.

## Not done

- LFM3 rounds 2 and 3 and Gemma on tasks50; the 27B on tasks50; the 63 newer tasks for any model.
- A limit on the length of a reply, and counting tool calls instead of requests.
