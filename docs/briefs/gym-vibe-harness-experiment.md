# Gym: Mistral Vibe harness comparison

**Date:** 2027-01-01  
**Objective:** Determine whether our reliability ceiling is primarily the model or the agent harness, and whether Vibe's tool interfaces are worth adopting in Meow/GymVM.

## 1. Compatibility gate — no new runtime port

Vibe is Apache-2.0 Python software (the current upstream manifest requires Python >=3.12). It is not a Node.js application. Do not assume its native Python dependencies work under Akuma or RustPython.

- Pin the upstream Vibe revision, dependencies, and installed version. Use its programmatic mode, disabling optional plugins, MCP, web/network services, telemetry and onboarding where applicable. Verify offline operation with the pinned version.
- Start on Linux/Ryzen with the existing local llama-server. Alternatively, keep inference on Yoga/Akuma and run the harness and isolated fixture execution on Ryzen/Linux via a restricted private endpoint. Both comparison arms must use the same topology.
- Vibe documents a built-in `llamacpp` provider at `http://127.0.0.1:8080/v1`; a custom OpenAI-compatible provider can point to a different host. Check the actual server model name, chat template and function-call parsing, not merely that plain text generation works.
- Do not introduce a Node.js dependency, port the full Vibe stack to Akuma, or change weights to get a failed compatibility test to pass. If Python/native dependencies block the host, record the failure and run the comparison on Linux. A port is a separate decision.
- Preflight two simple jobs: read a file and edit a file with independent verification. Confirm both Vibe and Meow actually execute valid tools and consume receipts. Preserve request/response samples, excluding credentials and private information. If a model cannot use Vibe's tool protocol, report that separately from task failures.

## 2. Matched-model comparison

Use the existing local Ministral checkpoint (record exact model/digest/quantization) and the existing Ternary-Bonsai-2-9B checkpoint. Do not introduce Devstral or another larger model into these four paired arms.

| Arm | Weights | Harness |
|---|---|---|
| A | Ministral | Stock Meow |
| B | Same Ministral | Stock Vibe |
| C | Bonsai | Stock Meow |
| D | Same Bonsai | Stock Vibe |

Keep each model's actual weights, server revision, chat template, backend, hardware, sampler settings, thinking policy, context capacity and task fixtures unchanged between its two arms. If an option is unsupported, report the mismatch and do not imply perfect equivalence. Vibe can use its native tool set and prompts; that is the intended treatment. Cross-model comparisons are secondary and must acknowledge different throughput, memory and tokenizers.

Use 16,384 context, 10 minutes, 50 model-response turns as initial caps. Count tool calls separately, including parallel calls. Also record generated and input tokens, cached/noncached prefill, all model requests (including compaction), and end-to-end wall time; do not hide inference spent on abandoned paths. Fix the caps before scoring and report any context/turn/time exhaustion. If context management differs natively, record it; do not retrofit a new compactor into either harness for this test.

## 3. Tasks and rollout

**Smoke/pilot:** the six existing local errands (preferences, inventory, elapsed, meeting, dispatch, reservations). Use the exact six local task IDs as defined by the frozen collection; no internet tasks. The collection reported 18/25 right for local tasks, not 12 separate local tasks.

Run one seed for each task and arm (24 episodes). Inspect compatibility and logs; do not claim a winner from these repeated development cases.

**Confirmation:** freeze 12 fresh local fixture tasks, drawn from existing Gym task families without opening sealed evaluation cases or reusing pilot instances. Include read/transform/write, small code fixes, multi-file work, structured output, invalid input checks, and read-only preservation. Use two seeds: 96 episodes across four arms. Budget time after the pilot; if necessary freeze a smaller complete paired sample rather than dropping failures or cherry-picking jobs. Do not tune prompts against the confirmation set.

Use the same clean disposable fixture and available utilities for every paired run; no access to graders, credentials, repository, network or host shell outside the sandbox. Vibe's internal approval configuration is not a substitute for the existing isolation. Grade artifacts plus required obligations, not confident-sounding final answers. Preserve verified outputs even when a response times out, using the same frozen grading rule for both arms.

## 4. If Vibe helps: component attribution, on development tasks first

Capture the actual model-visible system prompt, ordered JSON tool schemas, token counts, tool results and compaction messages from a pinned Vibe run. Check upstream LICENSE/NOTICE and individual source provenance before copying.

On the same model and Meow baseline, compare the following changes independently where possible; keep an unchanged control and the full Vibe arm. A tool definition is only comparable when its behavior matches the advertised contract.

| Variant | Change |
|---|---|
| E | Vibe system prompt, minimally adapted to the actual available tools |
| F | Vibe-compatible schemas/names/descriptions for tools with equivalent semantics (keep implementation fixed) |
| G | Add Vibe-style specialized read/edit/search tools and matching schemas, with other tools unchanged |
| H | Match Vibe receipt/error formatting, truncation and pagination defaults |
| I | Match Vibe loop/context policy only if earlier arms leave a measurable gap |

For G, compare a restricted Bash-only Vibe arm with full Vibe if useful. If F requires different behavior, label it a combined change rather than a schema-only result. Do not force incompatible prompts and tool contracts together. Measure token overhead per arm, including first prefill, and retain raw definitions for review. Adopt the smallest improvement that generalizes, not the largest copied stack.

## 5. Measures and decision

Primary: exactly correct whole tasks within the same limits; secondary: verified component correctness, wrong final claims, invalid arguments, repeated identical calls/receipts, input corruption, premature stops, time to first useful action, time per successful job, prefill/decode/compaction, peak context/RSS, and tool count. Record compatibility failures separately, but retain them in the practical harness viability report.

Report paired differences within each model and task, resampling whole tasks rather than treating seeds as independent. Distinguish native model+harness co-design from transferable tool improvements. A beautiful tool trace is not a completed task.

- If Vibe wins on both models: prioritize transferable harness changes.
- If it wins only on Ministral: investigate model-specific templates/tool training before switching.
- If tool schemas or specialized file tools reproduce the gain: adopt those in Meow; Vibe need not be deployed.
- If no credible gain: retain Meow; record the negative result and go back to recovery/compaction.
- If native Vibe cannot run on Akuma but wins on Linux: port only the beneficial pieces, preferably to the existing Rust/Python workflow.

Do not add neural predictors, ranked recovery interventions or an economic scheduler to this baseline. Freeze the run plan and source revisions, use Gym's invocation ledger (`experiments/record.sh`), retain raw sanitized evidence, and commit the report to Gym. The desired deliverable is a reproducible matched comparison and a recommendation of what to reuse.

## References

- Vibe source and license: https://github.com/mistralai/mistral-vibe
- Python manifest: https://github.com/mistralai/mistral-vibe/blob/main/pyproject.toml
- Local providers: https://docs.mistral.ai/vibe/code/cli/offline-models
- Headless mode: https://github.com/mistralai/mistral-vibe/blob/main/docs/programmatic-mode.md
- Gym local errands: https://github.com/netoneko/gym/blob/75f5937/docs/errands-collected.md
- Gym LOCA context/tool results: https://github.com/netoneko/gym/blob/75f5937/docs/loca-list.md
