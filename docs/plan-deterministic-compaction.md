# Plan: compaction by rules instead of by the model

Frozen 2027-01-01 before the first run. The order is in [the brief](briefs/gym-deterministic-compaction-brief.md).

**Question.** Does Bonsai finish more work in ten minutes if old steps leave the prompt by fixed rules, without asking it for a
summary? And how much of that is only the larger window?

## The arms

| window | the model's summary | rules | none |
|---|---|---|---|
| 12,288 | **A** | B | C |
| 16,384 | D | **E** | **F** |
| 24,576 | G | **H** | **I** |

Bold: this round. The others follow when the instruments are known to work.

- Six errands that need no network: preferences, inventory, elapsed, meeting, dispatch, reservations. Seed 1 in every arm.
- Bonsai 9B Q2_0 on the yoga's GPU under Akuma, clock limit 960; the sandbox with Meow is on ryzen. Temperature 0.7, top_p 0.8,
  top_k 20, at most 256 tokens of thought. Tools: bash, python, write_text, read_file, edit_file, tasks. No recall tool.
- 600 seconds from the start to the last word, compaction included, and 60 requests. The server starts anew before each run.
- Compaction begins at 75% of the window in A, E and H. The summary has at most 400 tokens. The rules aim at 50%, leave 2,048 tokens
  free for the answer and keep the last four exchanges.
- F and I end when the window is full, and say so.

## What counts

First: wholly right jobs a minute, and wholly right within the time. Then: right parts, ends by deadline, cap or full window, highest prompt,
compactions and their time, tokens read again afterwards, the same call with the same output.

## Said in advance

- One seed is a first look. It can show that something is broken, not which arm is better.
- A run that never reached the limit says nothing about compaction. Such runs are counted apart: until the limit, E is F and H is I.
- The smoke runs of the file tools had `meeting` at 13,000 tokens when the time ran out. So 24,576 may not fill in ten minutes, and then H
  has nothing to show.
- The window costs little memory: 384, 512 and 768 MiB for the three sizes, measured on the yoga.

## Changes after the start

- 2027-01-01, after four runs of `preferences` (A, E, F, I: the same run four times, 25 s): **I goes first**, to see how far the prompts grow
  without compaction. **12,288 is dropped.** 16,384 comes later. Whether H is worth running depends on I reaching 18,432 tokens.
- The first start of the round ended after three runs: the new server asked for the GPU before the old one had let go of it. Fixed, tried 16 times.

## Change, 1 January 2027, second: arm I again

Arm I was stopped in its fourth run: Meow sent the results of a turn one at a time (`docs/batched-results.md`). With the fix it is run again from the start, all six errands, same seed and limits, into `r2`. The
runs of `r1` are not used for the comparison.

**Done, 17:52.** Result: [batched-results](batched-results.md). No errand reached 18,432 tokens, so arm H (24K, deterministic) would be the same runs again and is not started. Only `meeting` passes the 12,288 at which a
16K window would compact.
