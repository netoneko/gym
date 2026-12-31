# Preliminary: receipts and GLM's hunts, stopped on 31 December, 20:18

**Both experiments were stopped early, on the user's word, to be adjusted. Nothing here is a result.** The user had seen partial numbers before stopping, so whatever is changed now needs a new plan and fresh runs; these runs must not be mixed with them. Plans: [receipts](plan-fuse.md), [GLM with Socrates](plan-dogfood.md). The brief: [two parallel experiments](gymvm-parallel-experiments-brief.md).

## A. Does it help to show Bonsai the file it just wrote?

Four versions: `stock`; `prompt` (a sentence asks to print the file in the same command); `fusion` (the receipt shows the file, and a sentence says so); `quiet` (the receipt shows it, no sentence).

**Pilot, finished: 6 jobs, 2 seeds, 36 runs.** `quiet` did not exist yet.

| | Time per run | `cat`s of a file just written | Parts right |
|---|---:|---:|---:|
| `stock` | 82 s | 2.2 | 81% |
| `prompt` | 127 s | 1.2 | 73% |
| `fusion` | 109 s | 0.6 | 69% |

`fusion` against `stock`, job by job: 23% slower [+12, +38], in 6 jobs of 6.

**Main runs: 43 of 288, 10 or 11 of 24 jobs, one seed.** The next run was cut off and is not counted.

| | Runs | Time per run | `cat`s of a file just written | Parts right |
|---|---:|---:|---:|---:|
| `stock` | 11 | 103 s | 3.1 | 84% |
| `prompt` | 10 | 103 s | 1.1 | 80% |
| `fusion` | 11 | 123 s | 0.8 | 76% |
| `quiet` | 11 | 115 s | 0.5 | 88% |

Against `stock`, job by job:

| | Time | Slower in | Parts right, points |
|---|---:|---:|---:|
| `prompt` | +5% [-8, +21] | 5 of 10 jobs | -10 [-27, 0] |
| `fusion` | +15% [-1, +34] | 7 of 11 | -8 [-32, +18] |
| `quiet` | +9% [-7, +37] | 5 of 11 | +4 [-16, +27] |

- The receipt does what it was built for: far fewer `cat`s. Producing it costs about 8 to 10 ms a run.
- It has not saved time. Every range includes zero, so it is not shown to cost time either.
- Nothing is decided about parts right.
- Two runs of the same job and version easily differ by half. The step timing, which isolates the saved `cat`, was not run.

## B. Can GLM find the way back with Socrates?

A failed run, up to 8 tries, three ways: at random; GLM picks place and seed; GLM may also change things. "Right" means that **one command** came out right. Whether the whole job then succeeds has not been tested.

**16 of 24 hunts.** The 17th was cut off and is not counted.

| Failed run | What went wrong | At random | GLM | GLM with changes |
|---|---|---:|---:|---:|
| chain-3-plain-22 | made up its input | try 6 | try 2 | try 4 |
| chain-7-expect-22 | made up its input | try 3 | try 3 | try 2 |
| chain-11-plain-23 | swap of first and last line | no | no | no |
| chain-9-plain-21 | swap of first and last line | no | no | no |
| chain-8-care-22 | did a step twice | try 5 | no | no (out of messages) |
| chain-5-expect-22 | did a step twice | not run | not run | no |
| chain-1-look-21, chain-2-plain-21 | other | not run | not run | not run |

- On the five runs that all three finished, chance rescued 3 (30 tries), GLM 2 (29), GLM with changes 2 (30). One rescue is no lead. **So far there is no sign that GLM's choices beat chance**, and they took longer: 34 minutes against 19.
- No way rescued a swap: two runs, 24 tries each.
- Both rescues with changes used forced words, such as "Look at nutmeg.txt first." The same place and seed without them was wrong. **Those words tell Bonsai what to do** (in the swap runs even more so: "310 must be the last line"), so this is help from GLM and no sign that Bonsai would have recovered alone.
- Of 23 changed tries, 2 came out right.
- Socrates turned down 16 of 40 `force` commands, all for the same reason: more than 8 tokens. The message says "words", so GLM cannot count them beforehand ("310 needs to be appended to pigeon" is 9). That is the first candidate for the usability report.
- All 23 of those used forced words. Activations were changed in one try only (chain-8-care-22: values of `layer23.ffn_swiglu` set to 0), and GLM ran out of messages before it reached a command. There is nothing to say about activations yet.

## The data

- `evidence/fuse/`: `pilot.txt`, `pilot-runs.jsonl.xz`, `main-preliminary.txt`, `main-preliminary.jsonl.xz`; `scan.txt` and `noise.txt` are the groundwork.
- `evidence/dogfood/`: `hunts-preliminary.txt`, `hunts-preliminary.jsonl.xz` with every command, every try and GLM's messages.
