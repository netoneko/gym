# Preliminary: receipts and GLM's hunts, 31 December, 19:54

**Both experiments are still running. Nothing here is a result.** The plans are frozen and nothing gets changed because of these numbers. Plans: [receipts](plan-fuse.md), [GLM with Socrates](plan-dogfood.md). The brief: [two parallel experiments](gymvm-parallel-experiments-brief.md).

## A. Does it help to show Bonsai the file it just wrote?

Four versions: `stock`; `prompt` (a sentence asks to print the file in the same command); `fusion` (the receipt shows the file, and a sentence says so); `quiet` (the receipt shows it, no sentence).

**Pilot, finished: 6 jobs, 2 seeds, 36 runs.** `quiet` did not exist yet.

| | Time per run | `cat`s of a file just written | Parts right |
|---|---:|---:|---:|
| `stock` | 82 s | 2.2 | 81% |
| `prompt` | 127 s | 1.2 | 73% |
| `fusion` | 109 s | 0.6 | 69% |

`fusion` against `stock`, job by job: 23% slower [+12, +38], in 6 jobs of 6.

**Main runs so far: 34 of 288, the first 8 or 9 of 24 jobs, one seed.**

| | Runs | Time per run | `cat`s of a file just written | Parts right |
|---|---:|---:|---:|---:|
| `stock` | 9 | 86 s | 3.0 | 100% |
| `prompt` | 9 | 96 s | 1.2 | 89% |
| `fusion` | 8 | 109 s | 0.9 | 77% |
| `quiet` | 8 | 109 s | 0.5 | 93% |

- The receipt does what it was built for: far fewer `cat`s. Producing it costs about 8 to 10 ms a run.
- It has not saved time so far. `fusion` against `stock`: +14% [-3, +36]; `quiet`: +18% [-5, +55]. Both ranges include zero.
- No version has beaten `stock` in parts right on any job yet, but `stock` has made no mistake in these jobs, so it could only be equalled.
- **How much to trust it:** two runs of the same job and version easily differ by half. The step timing, which isolates the saved `cat`, has not been run.

## B. Can GLM find the way back with Socrates?

A failed run, up to 8 tries, three ways: at random; GLM picks place and seed; GLM may also change things. "Right" means that **one command** came out right. Whether the whole job then succeeds has not been tested.

**13 of 24 hunts:**

| Failed run | What went wrong | At random | GLM | GLM with changes |
|---|---|---:|---:|---:|
| chain-3-plain-22 | made up its input | try 6 | try 2 | try 4 |
| chain-7-expect-22 | made up its input | try 3 | try 3 | try 2 |
| chain-11-plain-23 | swap of first and last line | no | no | no |
| chain-9-plain-21 | swap of first and last line | no | no | no |
| chain-8-care-22 | did a step twice | running | no | running |

- On the four runs that all three have finished, **each way solved the same two**. GLM needed 5 tries for them, GLM with changes 6, chance 9. Two runs are far too few to call that skill.
- Both rescues with changes used forced words, such as "Look at nutmeg.txt first." The same place and seed without them was wrong. **Those words tell Bonsai what to do** (in the swap runs even more so: "310 must be the last line"), so this is help from GLM and no sign that Bonsai would have recovered alone.
- Of 11 changed tries, 2 came out right.
- Socrates turned down 9 of 21 `force` commands, all for the same reason: more than 8 tokens. The message says "words", so GLM cannot count them beforehand ("310 needs to be appended to pigeon" is 9). That is the first candidate for the usability report.
- Every changed try so far used forced words. No finished hunt has a try with a changed activation, so there is nothing to say about activations yet.

## The data

- `evidence/fuse/`: `pilot.txt`, `pilot-runs.jsonl.xz`, `main-preliminary.txt`, `main-preliminary.jsonl.xz`; `scan.txt` and `noise.txt` are the groundwork.
- `evidence/dogfood/`: `hunts-preliminary.txt`, `hunts-preliminary.jsonl.xz` with every command, every try and GLM's messages.

The final files will replace the ones called "preliminary".
