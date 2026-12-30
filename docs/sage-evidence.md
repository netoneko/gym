# What the measurements say for Sage

30 December 2026. One page to talk over. **Only the row marked Sage was measured in Sage**, which can report statistics per turn since today ([sage-stats.md](sage-stats.md)). The numbers come from the logs of `meow.py` with llama-server, and from replaying those logs. Model: Ternary-Bonsai-2-9B Q2_0, except where noted.

## Sage itself

Same 64 tokens as llama-server on 8 of 8 prompts, on the CPU, with Qwen3.5-0.8B ([sage-v0.md](sage-v0.md)). With the 9B on the Radeon, v0 and the version with statistics give the same tokens; the comparison with llama-server there is still open.

## Findings, strongest first

| Finding | Numbers | Source | How far to trust it |
|---|---|---|---|
| The 9B works locally and fails on the web | right: 18 of 25 local, 4 of 29 web; all 15 without an answer are web | [errands-collected.md](errands-collected.md) | frozen setup, 12 new tasks, written and graded by an AI |
| Half the calls bring nothing new | 842 of 1,605 | same | solid as a count; not the same as no progress (inventory: 55 of 93, and 4 of 4 right) |
| Empty results look like success | 354 of 444 report status 0; one command was sent 58 times | same | solid |
| One compaction loses about 40 % of planted facts, seven more hardly any | 48 of 48, then about 28, then flat | [compaction-study.md](compaction-study.md) | six scripted stories |
| A list without a model keeps as much as the model's summary | 31 against 28 of 48 after 8; 0 s against 41 s each | same | no difference shown; the saved time is real |
| The model's notes claim work nobody did | "Fixed test_..." in at least 3 of 6 stories with headed notes | same | seen in the text, not a rate |
| Compaction by itself does not free a stuck run | calls with nothing new: 47 % in the five before, 48 % in the five after | errands, recount | an earlier hint of the opposite came from spoiled runs |
| The state shows a coming wasted call, but no better than counting | 0.69 to 0.70 from block 15, 0.72 from the log (0.5 is guessing) | [errands-collected.md](errands-collected.md), end | 8 old runs, exploratory |
| The state knows whether work remains, from block 15 on | 0.95 of matched pairs, text 0.62 to 0.66; other kinds of task 0.87; but 7 of 12 where the model starts wrong | [signal-recheck.md](signal-recheck.md) | look back at 120 saved prompts, 15 templates; to be confirmed |
| Sage: doubt at the start of a turn adds little or nothing to counting | 0.677 with entropy, 0.627 without; the gain may be zero (-0.03 to +0.16) | [sage-stats.md](sage-stats.md) | frozen runs, first six turns, one token per turn |
| Single Dask changes are beyond it | 0 of 8, 32k context, no compaction; two of the eight need names the request does not give | `experiments/compaction/dask` | one attempt each |

## What follows, if it holds

1. The runtime writes the memory from what it saw. The model's own claims are kept apart from observations.
2. "Empty, status 0" is reported as empty.
3. Repeats and wasted calls are counted from the log. That needs no activations.
4. The full log stays on disk, and the list points into it.

Points 1 and 4 are untested on real work. The Oof comparison (own summary, list, request only) is next.

## Questions for Sol

- Answered: state readouts use a callback on named tensors. Same tokens; no cost when off, about 12 % slower with two blocks on.
- Snapshots: the recurrent blocks cannot be cut back. Is one snapshot before each tool result enough to replace a turn, and what does it cost with the 9B?
- What would show that the list is worse than a summary? Which case did the stories miss?
- Is the grading of the 54 errands sound where it was "partly" every time (iris, elapsed)?
