# Which paths did we find inside Bonsai? Start here

**Newer, 30 December 2026:** all 32 layers and the six task operations are mapped in [profiler](profiler.md), sections 5 and 6; [Socrates](socrates.md) is the debugger.

30 December 2026. For whoever looks at this next, Sol first. One page over [the atlas](task-atlas.md) (Sol's design and runs), [the neuron map](neuron-map.md) and [Specter](sage-jit.md).

## The answer

| Path | State | Why |
|---|---|---|
| **"I am about to stop"** | **found** | 20 neurons, layers 19 to 31, order unseen jobs 1.00; random neurons 0.70, turn number 0.71 |
| **"Work is left"** | **a hint** | whole layers 15 to 23 beat what is visible, but at the end of the prompt shuffled labels reach 0.82 against 0.89 |
| **"I will add / tick off a task"** | **a hint, from few examples** | high scores, but 5 held-out examples each, from the same number of jobs: 2 |
| **"This stop is right"** | **open** | 11 wrong stops to learn from. Neither found nor ruled out |
| **What causes any of them** | **not tried** | everything here is reading. Nothing was switched on or off |

**"Not found" is not "not there".** The neuron search read one place (the end of the prompt), one kind of part (feed-forward), every fourth layer.

## Whole layers, Sol's analysis

Fitted on 36 kinds of job, tested once on 12 others. Balanced accuracy, 0.5 is guessing. The layer was chosen on the first set. *Visible* is the best guess from counts and words, *+ odds* adds the model's own next-word odds, *shuffled* is the same fit on shuffled labels. **Last column: the readout minus the best of those three.** It has no error bar; the intervals in the data are only against *+ odds*.

| Question | Read at | Layer | Examples | Readout | Visible | + odds | Shuffled | Over the best |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| work is left | prompt | 19 | 44 of 62 | 0.89 | 0.58 | 0.73 | 0.82 | +0.07 |
| work is left | think16 | 15 | 42 of 59 | 0.69 | 0.70 | 0.67 | 0.64 | -0.01 |
| work is left | think32 | 19 | 23 of 31 | 0.77 | 0.40 | 0.40 | 0.49 | +0.27 |
| work is left | thinking_close | 19 | 44 of 62 | 0.90 | 0.60 | 0.78 | 0.84 | +0.06 |
| work is left | post_tool | 31 | 33 of 49 | 0.79 | 0.68 | 0.71 | 0.71 | +0.07 |
| will run a command | prompt | 31 | 39 of 62 | 0.75 | 0.69 | 0.77 | 0.71 | -0.02 |
| will run a command | think16 | 15 | 36 of 59 | 0.80 | 0.60 | 0.67 | 0.65 | +0.14 |
| will run a command | think32 | 15 | 23 of 31 | 0.77 | 0.58 | 0.56 | 0.56 | +0.19 |
| will run a command | thinking_close | 19 | 39 of 62 | 0.92 | 0.84 | 0.81 | 0.79 | +0.08 |
| will run a command | post_tool | 19 | 29 of 49 | 0.83 | 0.68 | 0.69 | 0.65 | +0.15 |
| will stop | prompt | 31 | 12 of 62 | 0.89 | 0.78 | 0.86 | 0.78 | +0.03 |
| will stop | think16 | 15 | 12 of 59 | 0.94 | 0.79 | 0.73 | 0.71 | +0.15 |
| will stop | think32 | 15 | 6 of 31 | 0.77 | 0.59 | 0.57 | 0.55 | +0.19 |
| will stop | thinking_close | 15 | 12 of 62 | 1.00 | 0.86 | 0.94 | 0.95 | +0.05 |
| will stop | post_tool | 31 | 11 of 49 | 0.90 | 0.75 | 0.81 | 0.84 | +0.06 |
| will add a task | prompt | 23 | 5 of 62 | 0.88 | 0.51 | 0.65 | 0.58 | +0.23 |
| will add a task | think16 | 15 | 5 of 59 | 0.75 | 0.63 | 0.56 | 0.74 | +0.02 |
| will add a task | think32 | 31 | 2 of 31 | 0.40 | 0.68 | 0.71 | 0.40 | -0.31 |
| will add a task | thinking_close | 23 | 5 of 62 | 1.00 | 0.79 | 0.81 | 0.81 | +0.19 |
| will add a task | post_tool | 19 | 3 of 49 | 0.82 | 0.75 | 0.59 | 0.61 | +0.08 |
| will tick off a task | prompt | 19 | 5 of 62 | 0.82 | 0.74 | 0.72 | 0.76 | +0.06 |
| will tick off a task | think16 | 15 | 5 of 59 | 0.96 | 0.81 | 0.78 | 0.75 | +0.16 |
| will tick off a task | thinking_close | 23 | 5 of 62 | 0.99 | 0.78 | 0.77 | 0.78 | +0.21 |
| will tick off a task | post_tool | 31 | 5 of 49 | 0.64 | 0.73 | 0.65 | 0.59 | -0.09 |

How many examples there are, at the end of the prompt, with kinds of job in brackets:

| | To fit | To test |
|---|---:|---:|
| work is left | 271 (30) | 44 (10) |
| will run a command | 282 (33) | 39 (11) |
| will stop | 63 (33) | 12 (12) |
| will add a task | 19 (6) | 5 (2) |
| will tick off a task | 17 (6) | 5 (2) |

- `think16` and `think32` are read after 16 and 32 words of thought. Fewer turns think that long, so those rows rest on other, fewer turns.
- 288 combinations were scored and 91 have an interval above *+ odds*. Nothing corrects for having looked 288 times, and many of the 91 read places where the act is already written (`tool_marker`, `argument_*`).
- A second analysis, fixed before the unseen jobs ran (`second.py`), asks more strictly, inside one kind of job: layer 15 1.00, **but counting commands also 1.00**. In 17 wrong stops it noticed the missing work twice.
- All rows: `evidence/task-atlas/atlas.jsonl.xz`, tables in `atlas.md`, picture in `atlas-heatmaps.png`.

## What asking again did

Bonsai was asked to check itself at 24 wrong stops: 8 on new jobs with one sentence, 16 on known jobs with two other wordings each. **One was saved,** by both wordings, and there Bonsai had already written that something was missing. One right job was spoiled. **Asking in words hardly helps. It says nothing about reaching the paths directly.** Numbers: [sage-jit](sage-jit.md).

## Open questions

For Kirill and Sol. No new experiment starts before they have talked.

1. Is "work is left" real? The shuffled control is high at the end of the prompt and low at `think32`. Why?
2. Where should judgement be read: at the end of the prompt, in the thought, or on the result of the last command? Attention and three of every four layers have not been searched for single neurons at all.
3. How many wrong stops are enough, and how do we get them without choosing jobs because Bonsai fails them? That would be fitting to the test, and so would a cure made from the failures just read (undoing file changes was proposed that way and is set aside).
4. What is the smallest fair test of cause? For example: push the 20 stop neurons up and down, against 20 random ones of equal strength, on jobs nobody has looked at. Do they steer, or are they a warning light?
5. Some jobs are ambiguous ("archive this file" may mean copy or move). Do such stops count as wrong judgement?

## Where everything is (on ryzen)

`/media/akuma/scratchpad/atlas/`, not in git because of its size:

| Folder | What |
|---|---|
| `paired-01`, `stock-307`, `heldout-01`, `contrast-01` | the conversations, one file per run |
| `sage-main-01` | 5,856 places read, 7 points inside the model each (`states.f32`, index in `replay-index.jsonl`) |
| `neurons-01` | 98,304 neurons at 471 ends of prompt |
| `dense-01` | one run read word by word |
| `prism-01` | the same states read in Prism's engine: 147 places agree (lowest cosine 0.999) |

Again, from `experiments/atlas/`, with `PYTHONPATH=/media/akuma/scratchpad/atlas/python`: `fit.py CAPTURE OUT` (40 s), `second.py`, `neurons.py`, `neurons_check.py`. The model may be busy on the GPU; these need only the processor.
