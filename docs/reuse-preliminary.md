# Preliminary: Socrates goes back without reading again (31 December, 22:20)

Plan: [plan-reuse.md](plan-reuse.md). **Ryzen is finished**: all 16 journals, all four ways. **The yoga under Akuma is not**: 13 of 16 journals, the three missing are among the longest. Reuse is off unless asked for.

| Against `off`, total time in Socrates | ryzen, Vulkan | yoga, Akuma, HIP |
|---|---:|---:|
| `off` once more (noise) | +0.2% (16 journals) | 0.0% (12) |
| `exact` | **-20.0%** (16) | **-31.6%** (13) |
| `aligned` | **-46.6%** (16) | **-52.9%** (13) |
| Mean of the journals, `exact` | -19.1% [-25.0, -13.1] | -26.7% [-35.0, -18.6] |
| Mean of the journals, `aligned` | -37.5% [-47.1, -26.8] | -43.6% [-53.3, -32.6] |

No journal got slower. The machines have different journals in their columns, so they are not to be compared with each other.

**The same?** Yes, without exception: every result, and the hash of the model's whole state after every command. Ryzen 512 of 512 rows for each way; the yoga 400 of 400 for `exact` and `aligned`, 338 of 338 for `off` once more.

**Against the hunts of that day** (they ran on the yoga under Pop, Vulkan) `off` differs in 96 of 512 rows on ryzen and 68 of 400 on Akuma. Some are only the `load` rows, which now say "not checked" because the replays skip the hash of the model file. In the others the branches have other words: the same seed gives other words on another GPU or backend. That is so with nothing kept, and under Pop on the yoga itself only `load` rows differed (77 rows). A branch belongs to its machine and build.

**Where the time goes** on ryzen: going back to a place took 541 s, with `aligned` 58 s; opening runs 324 s, then 186 s. Letting Bonsai write stays at 455 s.

**Memory.** One state is up to 239 MB. With the limit of 1,024 MB it was used up, and the process grew from 918 to 1,534 MB. Nothing more on the GPU. On Akuma neither was measured.

**With 256 MB** (ryzen, `aligned`, four long journals): all 154 state hashes the same, much of the gain gone.

| Seconds | off | 1,024 MB | 256 MB |
|---|---:|---:|---:|
| chain-9, unguided | 254 | 102 | 256 |
| chain-9, GLM | 138 | 46 | 100 |
| chain-9, GLM with changes | 133 | 66 | 100 |
| chain-11, unguided | 150 | 60 | 87 |

**What a hunt gains.** Less than this: GLM's own time was 3,555 of 6,329 s and stays.

**Departures from the plan.** The yoga was to run under Pop. It overheated in another job and was started again into Akuma; 5 of 16 journals had been done there (`yoga-pop-preliminary`). Under Akuma the GPU's clock is capped as for the Bonsai server, and each replay waits until the chip is below 60 degrees.

Tables: `evidence/reuse/ryzen.txt`, `yoga-akuma-preliminary.txt`, `yoga-pop-preliminary.txt`; every command with its times, words read and hashes: the `.jsonl.xz` beside them. Also new: [many tries from one place](socrates.md#many-tries-from-one-place) with its first use in `evidence/lab/chain-9-first.txt`, [Claude alongside GLM](alongside.md), [the stopped experiments](preliminary-20261231.md).
