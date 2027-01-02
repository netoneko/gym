# Plan: an explicit end, and stopping a turn that does nothing

2 January 2027, ryzen's GPU (Vulkan), frozen before the measured runs. First block of two hours, from 04:00. The brief is Kirill's. Code: `experiments/protocol`, sums in `frozen.sha256`.

**Question.** Is `done(result)` a reliable end for Bonsai 9B and LFM3 1.7B? Does ending a turn without an action early cost less than letting it run out? Not: whether answers get more right; nothing here checks them.

**Battery** (`battery`): the 18 tasks that one or both got clearly wrong in the first comparison, and four both got right: fs1-31 (reads), fs4-8 (exact output), nl-2685 (folders in folders), nl-7800 (nothing else may change). Chosen by outcome, so no success rate. Both models do all 22 in every arm that is run on all.

**The same everywhere:** the runner, prompt and grade of `docs/nl3.md`, six tools, 24,576, 300 s, 256 tokens of thought, seed 1, 0.7 / 0.8, each model's own message layout, a fresh machine for each run. Bonsai Q2_0, LFM3 Q4_K_M (3793e1e6…). Nothing else uses the GPU. The yoga runs LFM3 meanwhile; its boxes use a little of this machine's processor.

| Arm | |
|---|---|
| 0 | as before: words without a tool are the answer |
| D | a seventh tool `done(result)`. The prompt's last line, "reply with the full answer", becomes the brief's sentence. Words without a tool are no end: he goes back to before that turn with another seed, twice at most in a task, then the run has failed (`protocol`). The words are kept and shown, not counted |
| DN | D, and a note says that the reply was dropped because nothing was handed in. Only where D dropped one; until then both are the same run |
| DW1 | D, and a turn that has 1,024 tokens and no call begun is stopped there; again with another seed, then with a note, then the run has failed. On short tasks only where a turn reached 1,024 tokens; then `polyglot-c-py` of Terminal-Bench, with D beside it |

**A turn with several calls:** they run in order; `done` counts only as the last. If anything follows it, if it is there twice or does not fit its schema, the whole turn is refused before any of it runs. Calls that cannot be read and refused turns: two new tries in a task. A call that has begun is never cut by W1. What was thrown away stays on the account. Nothing that ran is run again; `test_contract.py` has all of this with a scripted model in the real machine.

**Later, in a second block:** W2 (33 turns; go on, go back, or start the conversation again, from the same state) on long tasks, and DE (`error(reason)`).

**Counted:** passed = the old grade and an end he chose; the grade without that; read by hand without model and arm in sight; `done` at once / after a retry / never; tokens and seconds, thrown-away ones apart. Saved and spoiled against arm 0 of the same model.

**Seen before the freeze:** five short trials. Bonsai handed in with done once and once answered in words three times over. LFM3 did that in three of three. DN was added for that reason.

**My guess (Claude):** D makes nothing better. Bonsai ends with done in 14 to 18 of 22, LFM3 in fewer than 5. DN brings most of them to an end. W1 is hardly touched by short tasks; in `polyglot-c-py` it saves minutes and does not pass it.
