# What Ternary-Bonsai 9B knows before it calls a tool again

29 December 2026. The protocol of [the Ministral study](ministral-tool-activations.md) on Ternary-Bonsai-2-9B Q2_0, as a reference for work on
activations, task tracking and encoding. Transcripts: `evidence/tools-20261229` (`b9yoga`). Scores of every site:
`evidence/bonsai-activations-20261229/scores.json`. **Steering at the planned site moves the margin and
changes no choice beyond the controls (below): the state shows the decision, it has not been shown to make it.**

## Setup

- 32 blocks, width 4096. Every fourth block is full attention, the others are linear attention (gated delta net). Ternary weights, read through a
  Hadamard transform. At four sites a block (attention output, residual behind it, MLP output, block output) the last token's row is captured: 128 sites.
- The model thinks first, cut at 32 tokens, so a decision has two points: **before** (the end of the prompt, behind `<think>\n`) and **after** (behind
  `</think>\n\n`, where the reply starts with `<tool_call>` or with text).
- Fixed before any capture: site `l_out-15`, half of the depth as `l_out-12` is in Ministral. All other sites are exploratory.
- Nearest centroid, leaving one task out, balanced accuracy, label permutations free and within strata, the maximum over all sites as the null for the
  best site. The statistics code is Ministral's (`analyze.py`).
- One attempt a task, sampled at temperature 0.7, on the Radeon 840M.

## Is the replay the real thing

- Prompt lengths equal the server's on all 90 decision prompts. (llama-server gives the template an empty `description` for a tool without one. That is
  four tokens for one tool, the constant gap that the Ministral replay had.)
- Greedy choice after the thinking equals the transcript's on 45 of 45 (bash) and 42 of 45 (bash+write).
- Three repeated prompts: identical bits. Residual sums hold to 2e-7 of the largest value.
- The output head computed outside llama.cpp (signs, Hadamard, ternary rows) gives its logits to within 0.02.

## Decision: call again or stop after the first result

tasks50. bash: 19 of 45 called again. bash+write: 23 of 45, the same tasks.

| balanced accuracy | bash, before | bash, after | bash+write, before | bash+write, after |
|---|---:|---:|---:|---:|
| prompt tokens | 0.604 | 0.098 | 0.647 | 0.646 |
| result length | 0.496 | 0.496 | 0.582 | 0.582 |
| words of the result | 0.611 | 0.611 | 0.400 | 0.400 |
| words of request, first call and result | 0.669 | 0.669 | 0.754 | 0.754 |
| words of the thinking | | 0.868 | | 0.734 |
| **planned `l_out-15`** | **0.837** | **0.974** | **0.737** | **0.911** |
| its p within strata | 0.0001 | 0.0001 | 0.0020 | 0.0001 |
| its p within strata, against the best of 128 | 0.0001 | 0.0001 | 0.064 | 0.0001 |
| best site | 0.935 `ffn-20` | 1.000 `attn-16` | 0.890 `attn-28` | 0.957 `ffn-18` |

Strata: prompt length and result length above the median, `error` in the result. Best sites are chosen on the same data and flatter themselves.
0.098 is what leaving one out does to a feature without information.

Direction fitted on one tool set, tested on the other without the tested task:

| `l_out-15` | bash to bash+write | bash+write to bash |
|---|---:|---:|
| before | 0.780 | 0.763 |
| after | 0.889 | 0.981 |

Reading:

- **After thinking the choice is in the state and carries over between tool sets.** That is close to the output, so it is expected.
- **Before thinking there is a lean.** In the bash arm it is well above every text baseline. In bash+write the planned site is no better than the words of
  the prompt. Later layers do better there (0.85 to 0.87 at `l_out-18` to `l_out-23`), but were not planned.
- Ministral had 7 calls among 46 tasks and prompt length at 0.885 against 0.903 for its planned site. The better sample is part of the difference.

### Where it turns into a tool call

Each block's output read with the model's own output norm and head: the margin of `<tool_call>` over the best other token. bash, after.

| block | AUC | margin, called | margin, stopped | first of all tokens when it called |
|---:|---:|---:|---:|---:|
| 11 | 0.591 | -7.4 | -7.6 | 0/19 |
| 15 | 0.913 | -4.1 | -4.9 | 0/19 |
| 17 | 0.955 | -1.7 | -3.2 | 0/19 |
| 19 | 0.998 | -1.2 | -3.8 | 0/19 |
| 21 | 1.000 | 0.5 | -4.7 | 13/19 |
| 24 | 0.990 | 0.5 | -7.3 | 11/19 |
| 27 | 1.000 | 5.7 | -8.4 | 18/19 |
| 31 | 1.000 | 6.8 | -5.4 | 19/19 |

The centroids separate the outcomes from about block 5 on, in directions the output head does not read as a call until 16 to 21.

### What it decides about

The thinking of the 19 that went on names three reasons: check what was changed, repair an error or a doubtful result, do the next step of the request.
15 of the 19 passed. Of the 26 that stopped 21 passed, so 5 stopped on a wrong result.

## Tool name and arguments

| | tasks | baseline | planned site | p within strata |
|---|---:|---:|---:|---:|
| `write_text` or `bash` first | 61 | 0.989 (which suite) | 0.989 | 1.0 |
| backslash in the written text | 15 | 0.938 (backslash in the request) | 0.679 | 0.29 |

No evidence of a signal of their own, as with Ministral: the task gives the answer away. Both need matched pairs.

Bonsai's calls carry arguments as raw text between `<parameter=text>` tags. There is no JSON escaping for it to get wrong, unlike Ministral.

## Tokens

`<tool_call>` 248058, `</tool_call>` 248059, `<think>` 248068, `</think>` 248069, `<|im_end|>` 248046. The output head is not tied to the embedding.
Its `<tool_call>` row has norm 0.739 (median 0.87), cosine 0.13 to 0.19 with the other tool and thinking tokens, 0.086 with `<|im_end|>`; 95 % of
random tokens lie within -0.001 and 0.096. The name's first token includes the equals sign (`=b`, `ash`), so a name contrast must end at `<function`.

## Steering

At `l_out-15`, last token, 45 bash tasks. Five folds: the direction (mean of "again" minus mean of "stop") never saw the task it is tried on. Dose 1 is
the whole distance between the means, about a third of the state's length after thinking and a fifth before. Controls of the same length: two Gaussian directions, two mean
differences under shuffled labels. Margin: tool call against the best other token, mean change with a 95 % interval over tasks.

| After thinking | dose +1 | dose -1 | up at +1, of 45 | choices changed |
|---|---:|---:|---:|---:|
| fitted | +0.92 +- 0.19 | -0.76 +- 0.14 | 45 | 0 |
| shuffled 1 / 2 | +0.42 +- 0.22 / +0.41 +- 0.15 | -0.28 +- 0.19 / -0.33 +- 0.13 | 32 / 36 | 0 |
| Gaussian 1 / 2 | -0.01 +- 0.08 / +0.01 +- 0.06 | +0.04 +- 0.09 / +0.05 +- 0.07 | 20 / 24 | 0 |

The median margin is 6.8 and the smallest 0.9, so a push of 0.9 has little to flip. Dose 0.25 moves the margin by 0.2. The shuffled directions reach about 40 % of the
effect, so part of it is not specific to the label.

Before thinking the thinking was generated again and the choice behind it counted, doses 1 and 2. The fitted direction at +2 gives +0.35 +- 0.36 and
turns 3 stops into calls; so does shuffled 1. At -1 and -2 it turns one call into a stop, as several controls do. No effect beyond the controls.

Raw trials: `evidence/bonsai-activations-20261229/steer-{after,before}-15.jsonl.xz`.

## Open

- Steering at `l_out-20`, where the state turns into a tool call, and at several layers or tokens at once: not run.
- One attempt a task: no estimate of how often the same prompt goes the other way.
- Split "again" into check, repair and next step, and "stop" into right and wrong. Five wrong stops are too few; more attempts are needed.
- Matched pairs: the same request and result length with a finished and an unfinished result.

## Reproduction

~~~bash
cd experiments/tool-activations/bonsai            # numpy needed; GPU machine and model: ACT_SSH, ACT_MODEL, ACT_VARIANT in states.py
# on the GPU machine: gcc -O2 -Iinc capture.c -o /root/act/capture -L/opt/llama-hip -lllama -lggml-base -lggml (llama.cpp fork akuma-hip 8af832456)
tar xJf ../../../evidence/tools-20261229/transcripts.tar.xz -C "$RUNS"
python3 capture_all.py "$RUNS/out-bonsai" "$STATES" && python3 scores.py "$STATES" > scores.json
python3 lens.py "$MODEL" "$STATES" decision-bash-after; python3 tokens.py "$MODEL"
python3 steer.py "$STATES" "$STATES/steer.jsonl" after 15 0 0.25,1 && python3 steer_scores.py "$STATES/steer.jsonl"
~~~

Model: `Ternary-Bonsai-2-9B-Q2_0.gguf`, SHA256 `1f884aa56aacd2bbbb2e4b7abaead2b1102b74a9c75a23fc33dab916813a384d`.
