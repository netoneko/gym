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
and per-turn results stay local. The run ledger records commands.
Only counts and scores are reported here.

The development planner takes `errands/` and the archived
`replay/plan.json`. The frozen planner takes `collect/runs/` and a
matching local CPU `llama-server` for templates and tokenization.
Run each resulting token plan through Sage on Vulkan and pass its
label file and corresponding statistics to the scorer.

```bash
sage "$model" --turns --blocks 15 --threads 4 --ctx 12288 \
  --batch 512 --ubatch 512 --gpu-layers 99 < "$scratch/frozen-input.jsonl" > "$scratch/frozen-stats.jsonl"
experiments/telemetry/sage-score.py "$scratch/dev-labels.jsonl" "$scratch/dev-stats.jsonl" \
  --frozen "$scratch/frozen-labels.jsonl" "$scratch/frozen-stats.jsonl"
```

## Measurements on Ryzen

The [pinned-model smoke](runs/20261230T131703Z-sage-pinned-bonsai-7.md)
loaded the 9B in the sandbox on CPU. The
[parity and timing run](runs/20261230T132143Z-sage-stats-bonsai-parity-63392.md)
used the Radeon 780M on the host, with four threads, context 2,048,
batch 256, microbatch 128 and auto flash attention. All four modes
matched 64 IDs on each of three existing prompts and on every timing
repeat. Eight interleaved repeats used the 435-token `nl-12333` prompt.

| Median | Sage v0 | Stats off | Logits | Logits and blocks 15, 19 |
|---|---:|---:|---:|---:|
| Prefill, ms | 1,956 | 1,887 | 1,854 | 1,985 |
| Decode, tokens/s | 24.33 | 24.46 | 22.41 | 21.40 |

Off-mode paired decode changes ranged from −0.12% to +4.17%. The
disabled path was within the run-to-run variation. The measured enabled
cost includes measuring the first decision. The block mode also
evaluates the last emitted token, with throughput still divided by
the 63 continuation decisions for comparison. A separate
[9B integration test](runs/20261230T133748Z-sage-stats-bonsai-logit-check-72438.md)
matched 32 IDs and all their logit rows bit for bit across two trials
with model memory reset. No energy or monetary cost was measured.

The [Qwen CPU model tests](runs/20261230T132541Z-sage-stats-qwen-model-tests-2.md)
passed, including residual capture, reset and snapshot continuation.
A [full-context on run](runs/20261230T132815Z-sage-stats-qwen-edge-on-29.md)
matched [all 17 off IDs](runs/20261230T132813Z-sage-stats-qwen-edge-off-8.md).
A [two-turn replay](runs/20261230T132817Z-sage-stats-qwen-raw-50.md)
wrote five vectors (20,480 bytes). Each first coordinate matched its
named readout. The model-free arithmetic tests, workspace format,
tests and Clippy passed, including the Gym probe feature and
[72-row real-model probe smoke](runs/20261230T132539Z-sage-stats-gym-probe-8.md).

### Development replay

[48 replay turns](runs/20261230T132557Z-sage-stats-dev-replay-68894.md)
used 22,412 prefilled IDs in 81 wall seconds. An
[archive check](runs/20261230T133104Z-sage-stats-archive-check-6.md)
compared the 48 prompt residual norms with the old float16 captures.
The median relative difference was 0.09% and the maximum was 0.36%.
The 40 previous-turn cosines differed by at most 0.0054. The archive
used a different backend and prefill schedule.
Of the 48 replay turns, 40 had eligible outcomes, 12 positive.
All eight runs contributed pairs.
The [whole-development count rerun](runs/20261230T132718Z-sage-stats-dev-score-67822.md)
gave AUC 0.718 on 344 turns, with shifted mean 0.502 and 95th percentile
0.596. The first-six results had only 40 within-run pairs.

| Measure | Count AUC on same rows | AUC | Shifted mean / 95th percentile |
|---|---:|---:|---:|
| Count | 0.575 | 0.575 | 0.508 / 0.775 |
| Count + entropy | 0.575 | 0.675 | 0.512 / 0.775 |
| Count + margin | 0.575 | 0.550 | 0.506 / 0.775 |
| Count + movement | 0.575 | 0.500 | 0.514 / 0.775 |
| Count + all three | 0.575 | 0.575 | 0.519 / 0.775 |

### Frozen replay

The [local plan](runs/20261230T132746Z-sage-stats-frozen-plan-70177.md)
matched recorded prompt lengths on all 313 turns in scope, covering
54 runs. The [Vulkan replay](runs/20261230T132753Z-sage-stats-frozen-replay-70294.md)
prefilled 166,639 IDs and forced 313 in 590 wall seconds. The decode
error scan was clear. The [single frozen score](runs/20261230T133743Z-sage-stats-frozen-score-70172.md)
used 252 eligible turns, 88 positive. Of the 54 runs, 34 contributed
158 within-run pairs.

| Measure | Count AUC on same rows | AUC | Shifted mean / 95th percentile |
|---|---:|---:|---:|
| Count | 0.627 | 0.627 | 0.513 / 0.620 |
| Count + entropy | 0.627 | 0.677 | 0.513 / 0.614 |
| Count + margin | 0.627 | 0.671 | 0.510 / 0.608 |
| Count + movement | 0.627 | 0.646 | 0.508 / 0.608 |
| Count + all three | 0.627 | 0.646 | 0.507 / 0.608 |

Entropy helped most on both samples. On the frozen runs it improved
the net count of correctly ordered pairs by eight out of 158. Margin gained
seven pairs and movement three. The shifts test the label association
of each score. The gains over counting are descriptive. Runs repeat
the same 12 tasks, and this sample covers early turns and one recorded
reasoning token per turn. Full-turn aggregates, later turns and task
progress remain untested here.

### Is the gain real? Not shown

Added in review, after the frozen look, with `experiments/telemetry/sage-gain.py`. The 54 runs are 12 tasks repeated, so whole tasks are drawn, not turns.

| Added to counting | Gain in AUC | 95 % interval |
|---|---:|---:|
| Entropy | +0.051 | -0.034 to +0.159 |
| Margin | +0.044 | -0.017 to +0.128 |
| Movement of block 15 | +0.019 | -0.032 to +0.076 |

All three include zero. Entropy gains on five tasks (most on `inventory` and `iris`), loses on two (most on `html4`) and changes nothing on the other five. Alone, without the counts, each is at the level of guessing (0.46, 0.45, 0.49).
So nothing here justifies a rule in Sage yet. The statistics read one token per turn, the first of the reasoning; doubt over the whole turn is the open question, and it needs new data, since these runs have now been looked at.
