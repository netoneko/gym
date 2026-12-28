# A limit on LFM3's thinking

92 % of what LFM3-1.7B writes in the agent tasks is thinking. llama-server cuts a reply's thinking at `reasoning_budget_tokens` and closes it; meow sets it for every reply
(`MEOW_THINK=any:96`), or by lifecycle state (`MEOW_THINK=start:512,failed:512,any:64`, states of `docs/lifecycle.md`).

50 tasks, three rounds each, yoga's Radeon 840M at 2400 MHz, 28 December 2026, order none, 256, 96, state, state, 96, 256, none, 96, none, state, 256; second stop rule and a 30 s limit on
commands in all of them.

| thinking tokens a reply | passed | commands a task | tokens a task | seconds a task | verified an hour |
|---|---:|---:|---:|---:|---:|
| no limit | 119/150 | 2.8 | 1300 | 14.4 | 198 |
| 512 at the start, after a failure or a look; 64 otherwise | 118/150 | 4.1 | 921 | 10.0 | 284 |
| 256 | 120/150 | 3.7 | 974 | 10.6 | 272 |
| **96** | **121/150** | 5.0 | 737 | **8.0** | **363** |

- The tightest limit does best: 83 % more verified tasks an hour, and no fewer passes.
- The model tries things instead of thinking about them: more commands, each cheap. A command costs milliseconds here; where commands are slow or cannot be undone, this trade is worse.
- Limits by state gain nothing over one number.
- These tasks take a handful of commands. Nothing here says what 96 does to work that needs a plan.
