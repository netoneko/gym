# How a worker's run ends: the default for new runs

2 January 2027. What the execution-protocol rounds ([first](execution-protocol.md), [second](execution-protocol-2.md)) came to. It holds for runners written from now on; older runners, frozen plans and their evidence stay as they are.

- **No `done`, no `error`.** In no tool list, no prompt, no rule. Requiring `done` threw right work away; `error` was never called in 22 short tasks. Whether it helps in long work is open.
- **Words without a tool are the answer** and end the run. Nobody goes back because a tool was not called. A reviewer may refuse an answer only where a plan says that there is one. He is part of the runtime and no tool of the worker.
- **A call that cannot be read** ends a short run, as it always did.
- **Nothing happens at a number of turns.** Of eight runs at turn 33 two were right. The limits are time, tokens of a turn, and memory.
- **The stop for turns that write on without a call** (1,024 tokens for Bonsai, 2,048 for LFM3) is an experiment, off unless a plan turns it on.
- **A turn's name is used once in a run**, also when a run goes on from an older one. The memory finds calls by that name.
- **Going back is for what the model remembers.** The machine stays as it is, or the try has a machine of its own that was brought there.

Checked with scripted workers in real machines: `experiments/semantic-intervention/test_run.py` and `experiments/glm-recovery/test_run.py`.
