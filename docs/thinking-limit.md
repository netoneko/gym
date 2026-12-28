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

## The same tasks with another model's answers

`MEOW_AGREE`: Ministral-3-3B runs each task first (0.7 to 1.0 s) and its printed output is kept; LFM3 ends as soon as one of its commands prints the same. 150 tries of 50 tasks an arm, same machine,
same day. The first two rows used the first set of answers, which made one task (`nl-2307`) fail every time: Ministral had printed a wrong intermediate result and then corrected itself. `answers.py`
now counts the first command's output only if the model then finishes; the lower rows use that.

| | passed | seconds a task | verified an hour | with Ministral's time |
|---|---:|---:|---:|---:|
| limit 96, first answers | 126/150 | 5.6 | 544 | |
| limit 32, first answers | 119/150 | 4.0 | 720 | ~610 |
| limit 32, no answers | 117/150 | 5.0 | 558 | 558 |
| limit 96, fixed answers | 129/150 | 4.8 | 651 | ~540 |
| **limit 32, fixed answers** | **126/150** | **3.2** | **935** | **~710** |
| limit 16, fixed answers | 127/150 | 4.9 | 621 | ~520 |

- `nl-2307` passes again: 8 of 9, against 0 of 6.
- The answers cost something on a few tasks. `ic-18` went from 2 of 3 to 0 of 9: both models print the same wrong thing, and the run ends on it.
- 16 is no better than 32: the replies are shorter, but there are more of them.
- The last column adds a second request to Ministral as `answers.py` makes it. Holding both models in memory at once was not timed.

## Other models, on a Radeon 780M

The workstation (Ryzen 7 8845HS, Pop!_OS, our llama.cpp with Vulkan), the same 50 tasks, one round for each 50 tries. Kernel builds ran beside some of it, so differences of ten percent or so mean
nothing. "All" is limit 32 with fixed answers.

| model (Q4_K_M) | | passed | tokens a task | seconds a task | verified an hour |
|---|---|---:|---:|---:|---:|
| Qwen3.5-2B | no limit | 64/100 | 605 | 9.2 | 249 |
| Qwen3.5-2B | limit 32 | 65/100 | 456 | 6.0 | 392 |
| Qwen3.5-2B | all | 62/100 | 509 | 6.0 | 369 |
| Gemma 4 E2B | no limit | 78/100 | 600 | 10.6 | 265 |
| Gemma 4 E2B | limit 32 | 40/50 | 223 | 4.4 | 660 |
| Gemma 4 E2B | all | 76/100 | 195 | 3.4 | 808 |
| LFM3-1.7B | no limit | 9/14 | 1993 | 27.9 | 83 |
| LFM3-1.7B | limit 32 | 44/50 | 481 | 5.9 | 536 |
| LFM3-1.7B | all | 42/50 | 261 | 3.4 | 897 |

- The thinking limit pays on every model: verified tasks an hour rise 1.6 times for Qwen and 2.5 times for Gemma, and the pass rate does not fall.
- The answers help LFM3 most, because LFM3 goes on after it has the result. Gemma stops by itself after about one command, so there is less to save. For Qwen they gained nothing.
- The time of the model that makes the answers is not in these rows (0.7 to 1.0 s a task).
- LFM3 without a limit was stopped after 14 tasks (28 s each); its row is only a rough figure.

## Gemma 4 E2B on the yoga

Radeon 840M under Akuma, one round of the same 50 tasks an arm. The GPU build has no kernel for plain float matrices, so Gemma's 71 (`per_layer_model_proj`, `inp_gate`, `proj`) were converted to Q8_0;
the rest of the Q4_K_M file is unchanged. About 30 tokens a second.

| | passed | tokens a task | seconds a task | verified an hour |
|---|---:|---:|---:|---:|
| no limit | 43/50 | 558 | 14.9 | 208 |
| limit 32 | 42/50 | 217 | 6.2 | 486 |
| limit 32, answers | 37/50 | 209 | 5.3 | 503 |

LFM3 did 558 and 935 on the same machine. One round says little about the pass rates: five tasks either way is noise.

## Our build against the older Vulkan build, Gemma on the workstation

Both use Vulkan on the workstation: our own GPU kernels run only on the yoga. 24 recorded requests replayed at temperature 0, two passes, the same 1561 tokens written each time.

| | written, tokens a second |
|---|---:|
| older Vulkan build (our fork at `9d50d17f7`, not upstream llama.cpp) | 48.0 / 46.9 |
| ours (`9e7e0817e`), no guessing | 48.6 / 47.4 |
| ours, guessing the next tokens from earlier text | 65.5 / 62.0 |

Reading was 290 to 312 tokens a second in all three. The whole gain, about a third, comes from the guessing.
