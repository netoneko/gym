# GymVM: activation-guided rewind on Ryzen

**Exploratory experiment brief for Claude — 31 December 2026**

## Question

Can we locate an impending incorrect semantic decision from the model's internal execution state, then recover by rewinding to a useful place? This is a capability experiment, not a speculative-prefill optimization. The model, weights, task, and total inference budget should remain fixed while the runtime improves its ability to use and recover its reasoning.

Use Bonsai first; once the mechanism is validated, repeat with the Qwen variant on the same task families. Do not assume corresponding neurons encode corresponding concepts merely because two models share an architecture.

## Existing infrastructure

Base: main at [45080e5bfa](https://github.com/netoneko/gym/commit/45080e5bfa). See [Socrates](https://github.com/netoneko/gym/blob/main/docs/socrates.md), [lab.py](https://github.com/netoneko/gym/blob/main/experiments/dogfood/lab.py), and the [frozen rewind plan](https://github.com/netoneko/gym/blob/main/docs/plan-back.md). The latter already proposes 400 unguided trials at 50 points in seven failed runs; let it finish or reuse its results. Do not interrupt or silently change that frozen study. Run this follow-up when Ryzen is available.

Use the existing Python wrapper, sandbox and Sage debug port. Socrates has breakpoints on individual tensor values and row norms, can inspect and intervene in supported per-token tensors, and supports exact/aligned rewind state reuse. Full recurrent memory (`new_state`) is not exposed for inspection or intervention. Consequently, this experiment traces accessible activations; it cannot claim to reconstruct every causal factor in the recurrent memory.

## Stage A — Collect contrasting trajectories

1. Start with the existing rewind study evidence. Find task/place combinations with both correct and incorrect continuations, under the same model, identical prefix and initial sandbox state, and no forced words.
2. If matched contrasts are absent (chain-9 may have no successful branch), choose prospectively from other jobs or earlier breakpoints. Do not count a forced answer as a naturally successful run; keep such interventions separate.
3. Reproduce a small set of matching seed pairs on Ryzen/Vulkan, aligned reuse, 1 GiB cache. Suggested initial target: up to eight diverse task instances, up to eight seeds per chosen start point. Use more starts only if necessary to acquire contrasts and document the selection. This is an exploratory subset, not a power calculation.
4. Record token IDs, token positions, phase markers, available next-token logits/probabilities, and accessible layer outputs before each next-token decision. Begin with residual/layer-output rows for a coarse selection of early/mid/late layers, including layer 14 if supported. If the port permits, later collect all accessible layer-output rows for promising intervals, then FFN or attention components. Avoid dumping every intermediate high-dimensional tensor by default.
5. Record exact model hash, build, backend, seed, position convention, prompt and environment-state identity, actual tools and responses, and independent judged outcomes. Capture both local repair success and eventual full-job completion where available; do not conflate them. Never pass hidden benchmark answers, tests, or Diogenes' judging decisions into the model.
6. Verify tracing is observational: a traced and untraced replay, same seed and settings, must yield identical token IDs and corresponding state hashes if available. Measure tracing overhead. If tracing changes behavior, investigate before drawing conclusions.

Store compressed arrays plus JSONL indexing metadata under an evidence directory. Review storage estimate from real tensor widths, token count, and dtype first. If using lossy compression or reduced dimensions, record it and preserve a small full-precision calibration set.

## Stage B — Analyze divergence, not just distance

For same model and identical prefix, deterministic forward activations should agree within verified numerical tolerance. Different RNG seeds can choose different tokens from the *same* distribution. First token divergence is not necessarily first semantic error. After token divergence the hidden states are conditioned on different text, so a large activation difference is expected and not evidence of causality.

Align trajectories by observable boundaries: start of turn, phase change, tool marker, meaningful command components where alignment is possible. Preserve exact shared-prefix pairs. Report unmatched regions rather than pretending different token sequences align position by position.

At matched landmarks:
- Measure cosine distance and normalized activation distance by layer.
- Compare next-token margin, entropy and selected-token log probability.
- Where appropriate, use a simple regularized linear probe on activation features to predict later *local repair failure*. Avoid using task IDs, ground truth, future tokens, judge outputs or future observations as features.
- Compare against inexpensive causal-time baselines: last N token IDs or text-derived features, phase, position, entropy/logit margin, and recent tool status. A probe that only rediscovers shell syntax, tool markers, thought length or task identity is not yet interesting.
- Split by entire task family/instance before fitting preprocessing or probes. Keep all seeds, paired runs, and rewind points from a shared underlying task in the same split. Use grouped validation; never randomly split tokens or seeds from one trace across train and test.
- Report AUROC and precision-recall (with prevalence), calibration, false positives, earliest useful detection lead time, and uncertainty resampled by task. Report failure classes separately where the data supports it.

If too few distinct tasks contain both outcomes, produce descriptive traces only: no generalization claim. Freeze a new cohort before confirming a selected layer or threshold.

## Stage C — Does the signal select a better rewind?

On held-out tasks, compare equal-budget policies:

1. No rewind (ordinary continuation).
2. Rewind to fixed landmark (e.g. beginning of the current thought).
3. Rewind to a randomly chosen eligible landmark.
4. Rewind to the landmark selected from the activation predictor.

All recovery policies must have the same maximum retries, sampling rules, and budget, including all discarded decode and prefill tokens, tool calls, snapshot/restore costs and elapsed time. Compare both equal total forward-token budgets and equal wall-clock budgets. Keep the thresholds and selection policy frozen before reviewing held-out outcomes.

The online policy may use its own activation history to choose a point just before the first sustained increase in predicted failure risk, with an explicitly frozen look-back window. Do not compare to an outcome-aware policy as though it were deployable; the benchmark judge can score outcomes but cannot reveal when or where to rewind. Restore *both* neural state and sandbox state, and choose a fresh seed or explicitly defined new sampling policy; restoring identical state and RNG simply repeats the same decision.

Primary metric: full-job success at fixed budget. Secondary: recovery rate, false alarms, number of speculative/replayed tokens, time to completion, and state-cache overhead. A local repair is not sufficient to claim end-to-end improvement.

## Stage D — Causal intervention (only if A–C justify it)

Within the same model, choose a matched semantic location where the accessible activations differ and patch a limited row/component from successful to unsuccessful runs. Use supported Socrates semantics: the intervention occurs as the preceding token is processed, before the next decision; document precise indexing. Start with one or two layers/positions selected on exploratory traces, and use fresh tasks for confirmation.

Controls: no intervention, identity patch, unrelated or matched random donor, and the reverse bad-to-good direction; include a no-op retry matched in seed. Report both local logit change and actual repair outcomes. A successful donor may carry answer information, so clean-to-failed patching is a causal diagnostic, not a proposed autonomous repair policy. Never transplant full states across different weights or incompatible architectures without explicit representation alignment.

Reference: [Zhang & Nanda, Towards Best Practices of Activation Patching (ICLR 2024)](https://arxiv.org/abs/2309.16042).

## Qwen comparison

Repeat the same benchmark and feature extraction with the supported Qwen build, separately calibrating its probe. Compare recovery curves, detection lead time, within-model layer localization, and incremental usefulness over text/logit baselines. Test whether a comparable semantic feature exists rather than blindly comparing raw activation coordinates. Verify tokenizer, architecture, tensor layout, and backend before drawing any cross-model conclusion.

Optional later experiment: compare normal rewind with isolated correction from the same model—provide the task, relevant observed state, and proposed command, but remove the preceding unsuccessful reasoning. Match total inference budgets. Prior art: [Scaffolding a Single Frozen Small Language Model in Three Roles at Inference Time (2026)](https://arxiv.org/abs/2604.11465v3).

## Stop/go

Ship the smallest observational trace collector first, not a new runtime. Preserve negative results. If activations do not beat simpler predictors, use those predictors or retain fixed rewind; do not force neural intervention. If activation-guided rewind beats controls on held-out jobs under equal resources, consider exposing the predictor through Specter as a generic diagnostic breakpoint.

The question is not whether a failed trace looks different in retrospect. The question is whether its state contains a usable, prospective signal, early enough to improve execution.
