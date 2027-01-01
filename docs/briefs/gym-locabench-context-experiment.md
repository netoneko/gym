# GymVM — LOCA-bench: context as working memory
**1 January 2027 | Experimental handoff for Opus**

## Objective

Run Bonsai on the publicly available LOCA-bench, comparing a **16K versus 24K allocated context window** under the same ten-minute deadline and tool-turn allowance. Determine whether additional working memory improves complete task success, reduces repeated retrieval, or merely prolongs unsuccessful trajectories.

Do not change the currently frozen prevention experiment or replace the existing GymVM execution architecture.

## Background and evidence

Gym's prevention pilot and interim confirmation produced 11 context-overflow terminations in 103 distinct executions. On Yoga specifically, three of 42 distinct executions exhausted their context. The three overflow traces averaged 303 seconds and 38.3 turns at nominal 12K capacity. A simple linear continuation model estimated about 414 seconds / 53 turns at 16K, and 635 seconds / 81 turns at 24K, if the model kept working and existing limits were removed. These are extrapolations from just three traces, not measurements at the larger capacities; attention cost, changed decisions and KV memory pressure are unmeasured.

The practical idea is to allow a larger working set within a limited execution horizon, so Bonsai can retain useful file contents and tool responses rather than repeatedly retrieving them. Limiting turns may encourage larger useful actions, but that is a separate hypothesis and should not vary between the first two arms.

### Critical distinction: allocated capacity versus information load

LOCA-bench does **not** normally sweep the model's actual context-window capacity. It varies the size of synthetic environments while evaluating models at their supported maximum context size. The environment description length is estimated by collecting reference tool outputs and tokenizing them with a GPT-4 tokenizer. A nominal 8K environment is not a guarantee of an 8K live context on Bonsai; task instructions, tool schemas, reasoning, repeated retrieval and different tokenizers all matter.

Thus distinguish:

- **C:** actual Bonsai context capacity configured in the backend.
- **L:** upstream LOCA environment-description target.
- **O(t):** actual occupied context, measured using Bonsai's tokenizer and runtime counters.
- **T:** wall-clock budget; **N:** interaction budget.

The published result that success drops as L increases does not contradict the hypothesis that increasing C at fixed L can improve execution.

## Prior art and implementation sources

1. Zeng, Huang & He, [LOCA-bench](https://arxiv.org/abs/2602.07962), 2026; [paper HTML](https://arxiv.org/html/2602.07962v1); [MIT-licensed upstream repo](https://github.com/hkust-nlp/LOCA-bench); [leaderboard](https://loca-bench.github.io/). Fifteen tasks, five environments per task per nominal load. Opus 4.5 achieves 96%, 84%, and 84% at nominal 8K, 16K and 32K loads with its own context capacity and harness. These are reference results, **not matched controls** for Bonsai.
2. Fan et al., [An Empirical Study of Harness Design for Coding Agents](https://arxiv.org/abs/2609.20804), 2026. Four capacity budgets, five management policies, 176 settings: the benefit of context management primarily tracks avoidance of overflow.
3. [Bud ContextCompact 2.0](https://arxiv.org/abs/2610.25516), 2026. Smaller models benefited from selectively compacted history in recall tests; summarization latency erased a task-success gain under a fixed deadline in a larger-model experiment.
4. Lindenbauer et al., [The Complexity Trap](https://arxiv.org/abs/2508.21433), 2025. Observation masking reduced cost while maintaining SWE-bench performance relative to summarization.
5. [The Illusion of Diminishing Returns](https://arxiv.org/abs/2509.09677), 2025. Controlled history perturbations support self-conditioning on earlier errors; synthetic tasks, not a direct proof for Bonsai.
6. [CrossCodeEval](https://arxiv.org/abs/2310.11248), 2023. Relevant cross-file context improves code completion; motivates retaining working data, but does not measure end-to-end agent completion.
7. Gym sources: [prevention snapshot](https://github.com/netoneko/gym/blob/4402429ee/docs/confirm-partial.md), [pilot](https://github.com/netoneko/gym/blob/4402429ee/docs/prevent-pilot.md), [raw traces](https://github.com/netoneko/gym/tree/4402429ee/evidence/recovery).

## Experiment 0 — integration and preflight

- Pin upstream LOCA-bench commit and dependency versions. Use the mock, local database-backed services; no real accounts or paid agent API calls are needed. Follow upstream license and attribution.
- Inspect GEM and the native ReAct evaluation path. Upstream exposes `loca run -c task-configs/final_8k_set_config.json -m MODEL --max-context-size SIZE`. It expects an OpenAI-compatible chat endpoint; choose a thin adapter to the existing Sage/Socrates/Bonsai path if needed. Inspect working CLI flags and actual backend support rather than assuming the example is sufficient.
- Preserve upstream task instructions, environment generation, tool contracts, workspace and deterministic judge. A transparent tool transport (native tool calls or faithful local bridge) is acceptable; do not add task-specific hints, reference answers or privileged judge access. If the Gym adapter changes the scaffold, label results **Gym-adapted LOCA-bench**, not official leaderboard results.
- Test one development instance end-to-end at each capacity before freezing: valid tool invocation, response serialization, pagination, workspace writes, context limits, deadline enforcement, result judging and receipts. Verify a reference trajectory or test fixture succeeds; use a fresh environment for each attempt. Keep smoke data separate from evaluation.
- Make sure the real backend has the requested capacity (nominal 16K and 24K; record exact token integers), usable decode headroom, and no automatic input truncation, summarization, tool-result clearing or fallback remote model. Check model's supported length, memory/VRAM and speed on Yoga before batch execution. Record any KV quantization/offload decisions identically across arms. If capacity is unsupported or causes OOM, report it as such.
- Verify the benchmark's environment load measure is not being mistaken for context capacity. Actual prompt and tool-result token counts must be taken from Bonsai, not estimated solely from upstream labels.

## Experiment 1 — capacity sweep at fixed load

| Arm | Actual capacity | LOCA environment target | Deadline | Max turns | History |
|---|---:|---:|---:|---:|---|
| A | 16K | 8K | 600 s | 50 | Raw |
| B | 24K | 8K | 600 s | 50 | Raw |
| C | 16K | 16K | 600 s | 50 | Raw |
| D | 24K | 16K | 600 s | 50 | Raw |

Use exact upstream `final_8k_set_config.json` and `final_16k_set_config.json`, or record how the matching states are generated. A/B and C/D must each use identical environment state, prompt, sampling seed and configuration. Different loads may not generate perfectly paired data; report comparisons across loads separately from within-load capacity contrasts.

**Primary comparison:** B−A. **Secondary:** D−C. The 16K load on 16K capacity is intentionally stressful: the reference data load may not leave enough room for reasoning or tool schemas. This is a valid observation, not an infrastructure failure if the backend is correctly configured.

The user explicitly requested 16K and 24K; 8K and 16K in the table refer only to environment load. No 12K or 32K runtime arms are required initially.

### Run protocol

- Model: existing Bonsai weights, exact quantization and decoding settings pinned. Run both arms of each matched pair on the same machine and backend; Yoga first. Ryzen may take distinct pairs, but do not split a pair between different machinery. Record machine, model hash, runtime hash, backend and power configuration.
- 600 seconds inclusive of inference, prefill/re-prefill, tool execution, retries and context processing. Exclude one-time model load/environment provisioning consistently and report separately. Stop when the model genuinely finishes or a limit is reached. Use a 50-turn limit in both capacity arms (proposal informed by our earlier discussion); record actual tool call count separately because a turn may contain multiple calls. Enforce a real deadline, including lengthy tool calls. Use equal sampling settings; if a weighted-token safety cap is retained, set the same nonbinding cap for both and report all hits; do not silently carry forward the old 12K expenditure cap as a context limit.
- Tell the model its remaining time/turn budget in identical format and at identical cadence. Capacity can be communicated identically in policy terms or kept hidden in both; freeze the chosen approach. Do not introduce additional prompt treatment per arm.
- Start with a small preregistered pilot: three diverse task families, one state each, both loads and capacities = 12 executions (up to two machine-hours). Select examples before outcomes and reserve other states/families for confirmation. Pilot is for feasibility and identifying failure classes, not statistical proof.
- Once integration is valid, freeze a confirmatory manifest. Prefer all 15 families × five states per load when affordable (75 paired states, 150 executions per load; 300 total, up to 50 machine-hours at the deadline). If too expensive, preregister a balanced smaller subset (e.g. 15 families × two held-out states per load) before running. Do not tune from confirmation outcomes.
- Randomize or alternate A/B and C/D order, keep environment pristine between executions and use sequential local runs where concurrent work would alter inference throughput.
- No experimental compaction, recovery, adaptive guard, model switching, task-specific scripts or oracle interventions in this baseline. Necessary isolation/safety mechanisms remain identical. Record format/tool errors separately; fix integration faults before freezing, never rerun just unfavorable outcomes once frozen.

## Measurements

Primary: upstream binary end-to-end success within the fixed deadline and turn limit. Do not score partial outputs as completed. Report paired wins/losses/ties by capacity and confidence intervals resampling task families rather than assuming states are independent. Keep pilot and confirmation separate.

Record per execution:

- Environment load label, exact upstream task/state ID, backend capacity, peak actual occupied context and context at each tool turn.
- Prompt/tool schemas, reasoning/output tokens, tool observation tokens, prefill/re-prefill and decode time, tool wall time, total elapsed time, turns and individual tool calls.
- Context overflow, wall deadline, turn limit, early completion, malformed tool call, unsupported operation, resource/system failure, partial output and wrong output. Distinguish overflow from single-response limits.
- Unique files read, bytes or tokens read, exact-repeat queries and responses, and versions/hashes where available. For mock services, track repeated identical queries/observations, pagination and repeated retrieval of unchanged records. Separate necessary revalidation from potentially redundant repetition. Keep measurements outside model context unless they are part of the fixed budget display.
- Correct workspace/database outputs according to the unmodified judge. If outputs are all correct at an intermediate point but lost later, log that separately where feasible without exposing judge feedback during execution.
- Cost per completed task and wall-clock latency distribution. Include all failures and aborted runs in cost; if zero successes report numerator/denominator rather than division by zero.

Save config, raw traces/receipts, judge results, aggregate tables and a concise report under a separate Gym experiment directory. Preserve source provenance, frozen manifest and seeds so it can be rerun.

## Interpretation and next step

- More success with 24K, fewer overflows: capacity likely enabled additional useful execution. Check whether repeated retrieval decreased.
- More success with 24K without fewer overflows: inspect working-set retention and task reasoning; capacity may improve choices before hitting a limit.
- Lower overflow but no success gain: larger memory alone does not fix execution; examine repeated actions, insufficient exploration, tool failures and premature stopping.
- Worse accuracy at 24K despite fewer overflows: potential occupied-context degradation or extra history conditioning; inspect actual occupancy and error traces, don't assume causation.
- If most tasks fail immediately because the interface is unsuitable, first establish a valid scaffold before drawing conclusions about context. Preserve the initial data.

After capacity baseline, investigate **32K context + fewer interactions (30/50/80 turns at 600 s)** separately, and test a history policy that retains useful working data and verified obligations while deduplicating obsolete observations, with no expensive LLM summarization initially.

**Working hypothesis:** generous capacity is useful, but the right objective is a productive working set and successful tasks per minute, not maximal context fill or maximal turn count.
