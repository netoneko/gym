# Local Qwen shell pilot

**Keep stock as the default.** Examples plus a signed intervention won one
extra file search over examples alone. The pilot is too small to establish
a gain. For the next experiment, start with stock and the four examples.

| Prompt | Intervention | NL2Bash /6 | InterCode /6 | Correct SKIP /4 | Mean ms | Tokens |
|---|---|---:|---:|---:|---:|---:|
| Plain | Stock | 2 | 0 | 2 | 364 | 188 |
| Plain | Always | 1 | 0 | 1 | 407 | 235 |
| Plain | Gated | 2 | 0 | 3 | 559 | 203 |
| Examples | Stock | 2 | 1 | 3 | 430 | 176 |
| Examples | Always | 3 | 1 | 1 | 471 | 219 |
| Examples | Gated | 3 | 1 | 3 | 709 | 199 |

One greedy attempt per condition on 16 prompts, giving 96 predictions.
Mean inference time includes the extra routing forward pass only for
gated trials. It excludes model loading, fitting, shell execution and
grading. Tokens are summed generation steps reported by the decoder
across each group of 16. These are local timings without repeated trials.

- The plain gated arm gained a correct SKIP for a question about grep.
  Neither plain arm solved any InterCode case.
- All example arms solved ic-17 by taking the last ten lines. For
  nl-12333 the two steered example arms used find with the correct filename.
  Stock with examples missed it. Always steering also lost two abstentions
  compared with gated steering.
- All six conditions failed the recursive rename. Stock without examples
  tried editing file contents with sed. Some wrong commands exit zero.
  The verifier compared the resulting tree to the reference solution.
- The examples condition was added after reading plain results. The same
  cases were reused. Treat both runs as exploratory. Do not compare these
  scores directly with the earlier exact-string agent benchmark, published
  InterCode scores or ASA's tool-call F1.

## Reproducibility

Linux x86_64, AMD Ryzen 7 8845HS, four CPU threads, BusyBox 1.36.1,
Qwen3.5-0.8B Q4_K_M, 512-token context, maximum 448 prompt tokens,
64 generation steps. SHA256 of the GGUF is
`bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517`.
The [runbook](experiment.md) records llama.cpp revision, input provenance,
training-free controller and sandbox contract. See
[raw predictions and scored rows](../evidence/pilot/). Both conditions
are deterministic in intent. Backend, hardware and floating-point changes
can change greedy decisions.

```sh
jq -scf experiments/summary.jq evidence/pilot/scores.jsonl
jq -scf experiments/summary.jq evidence/pilot/examples-scores.jsonl
```

Before transfer, freeze the prompt and test new paths, file contents,
and no-action paraphrases. Separate failures caused by missing BusyBox
flags from incorrect intent. For example, the pilot's find lacks the
-delete action used by Qwen. Add feedback and a second attempt as a
separate experiment so that recovery gets its own score.
