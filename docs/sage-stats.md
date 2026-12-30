# Sage statistics

Sage can write one statistics line after each turn. The normal greedy
path installs no callback. With states enabled, llama.cpp's eval
callback reads the last row of the selected `l_out-N` tensors when
they are available. This works with the pinned headers and library
and keeps the original prompt batches. A dedicated graph output would
need engine changes. The callback can break GPU graph fusion, so
parity and cost are measured with it enabled.

## Run it

Build as in [Sage v0](sage-v0.md). The pinned
`a5c906e234dd896beff7882dd406ca8f42b6b5a9` loads Q2_0 directly on
Ryzen. The revision checks are unchanged.

```bash
printf 'List active boxes.' |
  sage "$model" --text --count 32 --stats --blocks 15,19 --gpu-layers 99
sage "$model" --turns --blocks 15 --ctx 12288 --gpu-layers 99 < turns-ids.jsonl
```

`--stats` appends the statistics line after the usual token IDs and
timing line. Without `--blocks` it measures only logits. With blocks,
Sage evaluates the last generated token to get the end state when the
context has room. With a full context the end state is null. It takes the thinking state just after
the first `</think>` token, if present. Override the ID with
`--think-end ID` for models that use a different marker. `--turns`
accepts one JSON object per line with `prompt` (IDs to append) and
`output` (IDs to force, which can be empty). `reset: true` clears model
memory before the prompt. `new_run: true` also clears the previous
turn's reference vectors. Replay prints only the statistics line.
Applications can use `sage::stats` with their own turn boundaries.

| Field | Meaning |
|---|---|
| `sage_stats`, `mode` | Schema version 1, and `greedy` or `teacher_forced`. |
| `prompt_tokens`, `output_tokens` | Full prefix length at the prompt boundary and number of output IDs scored. |
| `prefill_ms`, `decode_ms` | Elapsed milliseconds for prefill and decode, including measurement work in those intervals. Replay prefill times only newly appended prompt IDs. |
| `probability`, `entropy`, `margin` | Each has `mean`, `min` and `last`, or null for an empty output. Probability is for the chosen ID. Entropy uses nats. Margin is the largest minus second-largest logit. All use the full unfiltered vocabulary. |
| `states` | `prompt`, `thinking`, and `end`, each null if absent or an array in block order. A row has `block`, `width`, `l2`, `cosine_previous` (same point and block in the immediately preceding turn), and `readouts`. An unavailable cosine is null. |

`--readouts FILE` loads a JSON object keyed by readout name. Each entry
has `block`, `weights` (one number per residual dimension), and optional
`bias`. JSON reports only the dot product plus bias. For example, this
makes a 4,096-weight readout for the 9B:

```bash
python3 -c 'import json; print(json.dumps({"first_axis": {"block": 15, "weights": [1.0] + [0.0]*4095}}))' > readouts.json
```

`--raw-states FILE` creates a new file of little-endian float32 vectors.
Read them in turn order, then prompt/thinking/end order, then block
order. Skip null points. Each vector has `width` floats. The JSON
contains no text or vectors. Memory is bounded by the configured
context, vocabulary, up to eight blocks and 32 readouts. Sage keeps
only running logit summaries and the current and previous turn's
selected rows.

## First look

Fixed before reading the frozen outcomes. Take the first six turns
from each run to keep this first look small. Match recorded prompt
token counts and force the first retokenized reasoning token. The
logs have parsed replies and no raw generated IDs. The development
plan uses the archived prompt and reasoning IDs in `replay/plan.json`.
The frozen planner uses a local template/tokenizer and checks that
the reasoning prefix extends the prompt. Reuse a prefix only when
its IDs match, and clear model memory at run boundaries or after
a prefix mismatch. No calls are executed.

Use the prompt's entropy and top-two logit margin, and block 15
movement (one minus cosine to the preceding prompt state). Compare
counting alone, each measure added separately and all three added.
Counting uses the earlier seven log measures. Score from turn two
onward, with a logged result, an available reasoning token, and a
non-`tasks` tool call. A positive label means the result brought no
new nonblank line after removing exit-status lines. Repeated or empty
output can still move a task forward. Full-turn entropy and turn-end
movement are outside this first look.

Fit standardized ridge with the earlier count penalty. Leave an
entire old run out at a time. For the frozen runs train on all eight
old runs and score all frozen runs once, with no fitting on them.
Compare positive/negative pairs only within a run, weighting by the
number of pairs. Shift labels circularly by a nonzero offset within
each run 200 times and refit for the control. Report the mean and
95th percentile control alongside each AUC. The earlier 0.72 is a
whole-development-set baseline. Repeat it separately and use the
count on the same rows for the first-six comparison.

Sources, task IDs and fixture licenses are in the [errand collection
report](errands-collected.md) and [preflight](../experiments/errands/collect/PREFLIGHT.md).
The planner and scorer are under `experiments/telemetry/`. Token plans
and per-turn results stay local. The run ledger records commands;
only counts and scores are reported here.
