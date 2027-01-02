# Plan: LFM3 1.7B on the 63 short tasks

2 January 2027, written before the runs. Yoga, the runner Bonsai had (`docs/nl3.md`): the same engine, system prompt, six tools, 256 tokens to think, 24,576 context, 300 s, nobody steps in, the same grade. Only the way messages are written differs, as LFM3's own template has it; `nl_lfm.py --check` compares it with that template over the 63 recorded conversations, 189 of 189 the same.

- Q4_K_M, as in the older rounds. Seeds 1, 2, 3 at 0.7 / 0.8, Bonsai's settings. Then seed 1 at 0.1 / 0.95: 0.1 is what his model file asks for. It also asks for top-k 50 and a repetition penalty of 1.1, which this engine does not do.
- One difference to Bonsai's run: commands now read from `/dev/null` (`serve.py`, corrected since). In Bonsai's run that touched one command, in a task he passed.
- Three tasks were tried before (nl-10775, fs1-32, nl-7813) to see that it runs: one passed as graded.
- Counted: as for Bonsai. The last output; any output; and seed 1 read by hand, with the same rules.

**My guess (Claude):** 25 to 33 of 63 as graded, Bonsai had 40; read by hand 33 to 40, Bonsai had 49. A third of the time.
