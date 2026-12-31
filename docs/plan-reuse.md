# Plan: does Socrates get faster when it keeps where it has been?

Brief: [optimization of Socrates](socrates-optimization-brief.md), phase A. Written before the measured replays; one journal (chain-3-plain-22--glm, 11 commands) was replayed on ryzen first to see that it works. Frozen: `experiments/reuse/frozen.sha256`.

**Why.** Going to a place reads the whole text again. On the yoga that is about 138 words a second and took 2,026 of 2,737 seconds. Of these, 745 s went to a place where that hunt had already been (54 moves), 706 s to another place in a turn already opened (46), 575 s to a turn not seen before (35).

**What is kept.** The state after all but the last word of a text, in memory, found by the exact words and only within one session. Branches share it and never write to it. Over the limit, the least recently used goes; one that is thrown out while in use still counts.

| `--reuse` | |
|---|---|
| `off` | as before; stays the default |
| `exact` | the same text again |
| `aligned` | also the longest kept beginning, but only up to the end of a batch of 512 words. The rest is then read in the same batches as without it. To have such beginnings, the state after the last full batch is kept too |

The brief asks for the nearest beginning. Going on from the middle of a batch would split the batches differently and could change the numbers, so it is left out. If `aligned` is not exact either, it is dropped.

**Work.** The 16 finished hunts of 31 December, 512 commands, each in a new process with nothing kept. No GLM, no commands executed: Socrates only writes them. Four ways: `off`, `exact`, `aligned`, `off` again; the order turns from journal to journal. Yoga (Pop, Vulkan, as in the hunts, Balanced) and ryzen (Vulkan), each for itself. 12,288 words of context, batch 512, all layers on the GPU, 1,024 MB. Afterwards the three longest journals once more with 256 MB, so that states get thrown out.

**Gate 1, the same.** Every result and refusal equal except times, and the hash of the whole state (memory of all layers, logits, position) equal at the point and on the branch after every command. The tolerance is what `off` against `off` shows; one replay showed no difference at all, so it is 0 unless the repeats say otherwise. Any other difference: the way is not recommended.

**Gate 2, faster.** Seconds inside Socrates, journal by journal against `off`. Aim: `exact` at least 10% less in total, without memory trouble. Whatever comes out is reported, also for journals that get slower.

Not measured: GLM's time, which is unchanged. In these hunts it was 3,555 of 6,329 s, so a hunt gets faster by less than Socrates does.
