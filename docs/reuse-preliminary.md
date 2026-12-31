# Preliminary: Socrates goes back without reading again (31 December, 21:18)

Plan: [plan-reuse.md](plan-reuse.md). **The replays are not finished**: 13 of 16 journals on ryzen (the last with two of its four ways), 5 of 16 on the yoga under Pop. The three missing on ryzen are the longest. Reuse is off unless asked for.

| Against `off`, total time in Socrates | ryzen | yoga, Pop |
|---|---:|---:|
| `off` once more (noise) | +0.4% (12 journals) | -0.6% (4) |
| `exact` | **-22.1%** (13) | -15.0% (5) |
| `aligned` | **-32.2%** (12) | -25.2% (4) |

The rows have different journals in them, so `exact` and `aligned` are not to be subtracted from each other. No journal got slower.

**The same?** Yes, so far without exception: every result, and the hash of the model's whole state after every command, 400 rows of `exact` and 338 of `aligned` on ryzen, 77 and 53 on the yoga. `off` against the hunts themselves, on the yoga: 72 of 77 rows equal; the other five are the `load` rows, which now say "not checked" because the replays skip the hash of the model file. Nothing else in them differs.

**Memory.** One state is up to 215 MB. At most 978 MB were kept; the process grew from 918 to 1,500 MB. Nothing more on the GPU.

**What a hunt gains.** Less than this: GLM's own time was 3,555 of 6,329 s and stays.

Tables: `evidence/reuse/ryzen-preliminary.txt`, `yoga-pop-preliminary.txt`; every command with its times, words read and hashes: the `.jsonl.xz` beside them. The other news of today: [Claude alongside GLM](alongside.md), [the stopped experiments](preliminary-20261231.md).
