# Socrates goes back without reading again (31 December)

Plan: [plan-reuse.md](plan-reuse.md). Sixteen recorded hunts, each played again four ways on two machines. **`aligned` takes away 47% of the time on ryzen and 60% on the yoga, `exact` 20% and 25%, and no bit of any result changes.** The plan asked for 10% from `exact`. **Since 31 December `aligned` with 1,024 MB is what Socrates does by itself** (Kirill's yes); `--reuse off` turns it off. In Sage's debug port it stays off unless the caller asks.

| Against `off`, total time in Socrates | ryzen, Vulkan | yoga, Akuma, HIP |
|---|---:|---:|
| `off` once more (noise) | +0.2% | 0.0% |
| `exact` | **-20.0%** | **-25.3%** |
| `aligned` | **-46.6%** | **-60.4%** |
| Mean of the journals, `exact` | -19.1% [-25.0, -13.1] | -26.6% [-34.1, -18.9] |
| Mean of the journals, `aligned` | -37.5% [-47.1, -26.8] | -50.1% [-59.3, -39.2] |

No journal got slower on either. The yoga gains more because reading is the larger part of its time there: 1,488 s of 1,824, against 853 of 1,331 on ryzen.

**The same?** Yes, without exception: every result, and the hash of the model's whole state after every command. 512 of 512 rows for each way, on both.

**Against the hunts of that day** (they ran on the yoga under Pop, Vulkan) `off` differs in 96 of 512 rows on ryzen and 101 on Akuma. 46 of these are only the `load` rows, which now say "not checked" because the replays skip the hash of the model file. In the others the branches have other words: the same seed gives other words on another GPU or backend. That is so with nothing kept, and under Pop on the yoga itself only `load` rows differed (77 rows). A branch belongs to its machine and build.

**Where the time goes.** Going back to a place: ryzen 541 s, with `aligned` 58 s; the yoga 937 s, then 85 s. Opening runs: 324 s, then 186 s; 560 s, then 311 s. Letting Bonsai write stays the same: 455 s and 321 s.

**Memory.** One state is up to 239 MB. With the limit of 1,024 MB it was used up, and the process grew from 918 to 1,534 MB. Nothing more on the GPU. On Akuma neither was measured.

**With 256 MB** (ryzen, `aligned`, four long journals): all 154 state hashes the same, much of the gain gone.

| Seconds | off | 1,024 MB | 256 MB |
|---|---:|---:|---:|
| chain-9, unguided | 254 | 102 | 256 |
| chain-9, GLM | 138 | 46 | 100 |
| chain-9, GLM with changes | 133 | 66 | 100 |
| chain-11, unguided | 150 | 60 | 87 |

**What a hunt gains.** Less than this: GLM's own time was 3,555 of 6,329 s and stays.

**Departures from the plan.** The yoga was to run under Pop. It overheated in another job and was started again into Akuma, where all 16 were done. The 5 done under Pop are kept apart (`yoga-pop-preliminary`). Under Akuma the GPU's clock is capped as for the Bonsai server, and each replay waits until the chip is below 60 degrees.

Tables: `evidence/reuse/ryzen.txt`, `yoga-akuma.txt`, `yoga-pop-preliminary.txt`; every command with its times, words read and hashes: the `.jsonl.xz` beside them.
