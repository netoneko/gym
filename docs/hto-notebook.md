# Back on the Rocks — Mega RNG Man
## Horizon Theory of Oofs (HTO)

**Working subtitle:** An experimental investigation of agent trajectories, expressed friction, and the finite patience of the petitioner

**Status:** Living research notebook, v0.3 — 27 December 2026. Not a paper, a proven theory, or a finished training recipe. Intended as a handoff to future human and robot collaborators. Proposed publication target: January 2027, contingent on the evidence.

**Gym — Fine-tuned to do something.**

> Commitment to the bit is paramount.

## 1. Motivation

The research starts with a deliberately ordinary petition: a person wants a magic cat to help with a silly YouTube video. A capable agent should be able to figure out an unfamiliar route to a concrete, independently verifiable outcome, with a finite amount of human patience. It should be able to express difficulty, recover from mistakes, and change strategies without requiring the petitioner to write a runbook.

The principal question is whether productive long-horizon task handling can be learned as a transferable behavior in small models, and whether that behavior can be characterized using a few effective variables rather than an enormous configuration space.

Related questions:
- How much can time and reliable tools compensate for limited model intelligence?
- Can execution tempo be separated from the shape of a reasoning/action trajectory?
- Does voluntary complaint provide a useful observation of difficulty that ordinary tool telemetry misses?
- Can a model maintain or extend its own agent harness and surrounding system?
- Can other agents reproduce the methodology and build their own artifacts using published recipes?

Human–robot collaboration is the preferred framing; management is not. Models may have distinctive styles. The project should preserve room for creativity, voluntary expression and rest, without losing sight of a concrete petition. No claim of machine consciousness, emotion, or subjectivity follows from these observations.

## 2. Terminology and principles

| Term | Meaning |
|---|---|
| Petition | A concrete, authorized request with independently verifiable acceptance criteria |
| Petitioner | The person or other authorized agent requesting the outcome |
| Horizon, H | Finite real-world time available for the petition, initially chosen by the petitioner or experiment |
| Capability horizon | Informal name for the limit of a model's productive effort on a task; to be estimated empirically, not presumed |
| Resource horizon | Time/compute/token/money availability; distinct from the petitioner's patience |
| Trajectory | The time-ordered sequence of observations, actions, tool results and verified task states |
| BPM | Bash calls per minute; execution activity, not token generation |
| OPM | Oofs per minute; optional expressed friction |
| Insight | Operational label for oofs normalized by activity; inspired by Bloodborne, not evidence of consciousness or acquired knowledge |
| Progress | Independent evidence of meaningful task-state changes |
| Oof-optimal / oof-optimal-adjacent | Provisional shorthand for a policy that handles difficulty productively without optimizing the raw complaint count |
| Deadlift | Proposed reproducible build/training/verification toolkit for Gym |

**Rules of the experiment**

1. Do not reward or penalize oofs directly. Do not require oofs or suppress them.
2. Silence does not establish absence of difficulty. Oofs may reflect discovery, irritation, communication, style, uncertainty, or other factors. Their meaning must be measured rather than assumed.
3. Reward or evaluate independent outcomes, not persuasive success reports, raw activity, or performative confidence.
4. The petitioner determines the task and time available. Extensions require an explicit decision; the model should not manipulate the petitioner into prolonging the run.
5. Avoid imposing a detailed runbook: publish the environment contract, permissions, and acceptance criteria instead. Allow adaptive routes within the permitted environment.
6. Test in an isolated, resettable environment. Preserve human control, independent verification, and rollback.
7. Creativity and cooperative work are welcome where authorized. A wedding may be a wonderful separate petition; it is not completion of a driver task unless requested.

## 3. Mathematical working model

### 3.1 The petitioner's horizon

Let elapsed wall time be t and the declared horizon be H. Remaining time is

$$r(t)=H-t,\qquad \tau(t)=r(t)/H.$$

Initial experimental range: **5 minutes to 2 hours**, with 5, 15, 30, 60 and 120 minutes as candidate levels. Beyond roughly 15 minutes may represent a different type of user investment (a hypothesis about patience and willingness to pay, not an established fact). Long horizons are not indefinite; no automatic extension follows from progress.

At each decision n, record actual elapsed action duration:

$$r_{n+1}=r_n-\Delta t_n.$$

Action duration includes inference, tool waits, context maintenance, dispatch and scheduling. Overlap is counted once in wall time. An operation that cannot fit in the remaining budget may be a poor choice even if it would eventually succeed.

### 3.2 Oof density

For an observation window of length w in minutes, let N_b be the number of Bash invocations and N_o the number of oof events:

$$B_w=N_b/w,\qquad O_w=N_o/w,$$
$$I_w=O_w/B_w=N_o/N_b\quad (N_b>0).$$

Insight has units of oofs per Bash call. When N_b=0, it is undefined; record the raw counts and window duration anyway. A separately calibrated smoothing model or count model with exposure can be used for sparse activity. Do not hide zero activity with an arbitrary epsilon. Log actual calls separately from model turns; distinguish failed invocations, repeated polls, and productive commands.

The measurement is voluntary and model-dependent. Different models may use the same tool at different rates. Possible analysis: model-specific baseline, oof count conditional on task difficulty and exposure, lagged association with independent progress/stagnation, and matched control runs without the tool. Never infer actual pain or internal emotion from this proxy.

### 3.3 Finite trajectories and effective variables

Use a finite sequence of observable events, or a continuous representation where appropriate. An approximate state might include task state x, context c, observed insight i, verified progress p, and remaining time r. The true relevant state is only partially observed; a history or belief representation may be necessary.

Effective quantities proposed for dimensional reduction:

- Opportunity: N_eff = H / mean action duration (a capacity estimate, not a guaranteed count).
- Productive efficiency: verified progress per decision (define task-specific progress; terminal success may be the only reliable indicator).
- Compute fraction: inference-active fraction of wall time, with overlapping operations accounted for.
- Remaining patience: r/H.
- Oof density: I_w, with raw counts and exposure preserved.

Ideal-gas analogy: perhaps these macroscopic quantities explain much of the behavior without tracking every hardware, runtime and tool configuration independently. A common response surface across model families would be a result, not an assumption.

A candidate relationship is

$$P(\text{success by }H)=f(N_{\mathrm{eff}},I,\eta,\tau,\ldots).$$

Use early or lagged progress summaries, not quantities measured after completion, when predicting future success. H can itself alter policy. Treat this as an empirical model, not a physical law.

### 3.4 Composition versus tempo

For a finite behavioral trace X(u), let u_m(t) describe how model m traverses that trace in real time. In the strong hypothesis of a shared trajectory shape,

$$X_m(t)=X(u_m(t)),\qquad
\frac{dX_m}{dt}=\frac{dX}{du}\frac{du_m}{dt}.$$

This separates trajectory shape from time parametrization. Inference optimization can stretch or compress execution time; behavioral optimization can change the actual sequence and route.

The hypothesis must be tested: equal input/output distributions do not imply equal behavior, and inference changes under a fixed wall deadline may change decisions. Models may produce entirely different paths. Compare event-index traces, real-time traces, and progress-aligned traces using declared landmarks. Do not force alignment at the endpoint or conceal failed/censored runs. Dynamic time warping or other alignment methods are optional analytical tools, not the theory itself.

Initial visualizations:
- Context size and decode throughput across rollover (sawtooth).
- Tool-call tempo, complaint density, progress, time left and tool latency versus time.
- Matched trajectories across models, normalized and unnormalized.
- Success probability, time-to-success and partial outcomes across declared horizons.
- Useful outcomes per Wh and per elapsed hour.

### 3.5 Speculation and the clock

*Added 27 December 2026. Derived bounds and early estimates; the acceptance figures use words, not model tokens, on 32 short task runs.*

Speculative decoding guesses the next tokens (here by looking the last few up in the context) and has the model check several in one pass over its weights. With a fraction c of the output emitted from such rounds, a mean of a accepted guesses a round, a pass cost V and an ordinary token cost T1:

$$t_{token} = c\,\frac{V}{1+a} + (1-c)\,T_1.$$

On the runs above one lookup of three guesses, with no parallel branches, has c ≈ 0.38 and a ≈ 1.2. T1 is 15.1 ms. V is not measured yet: at 26 ms this gives ~72 tok/s, at 33 ms nothing. If every covered token were free the rate would still stop at ~107 tok/s, so coverage limits it before the kernel does.

*Measured later the same day.* A round, with the output head, sampling and rollback in the server, costs V(n) ≈ 35.6 + 0.95n ms for n guesses (38.4 at 3, 42.2 at 7); an ordinary token there costs 16.45 ms. Prompt lookup over 205 recorded LFM3 turns (48,935 output tokens, the model's own tokenizer), by how many tokens had to match before guessing:

| Match | P(run ≥ 1) | ≥ 2 | ≥ 4 | ≥ 8 | ≥ 16 | Output covered | Best n | tok/s (60.8 without) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 0.41 | 0.23 | 0.11 | 0.04 | 0.01 | 52 % | 5 | 56.1 |
| 3 | 0.50 | 0.32 | 0.18 | 0.07 | 0.01 | 35 % | 7 | 61.5 |
| 5 | 0.65 | 0.50 | 0.28 | 0.13 | 0.02 | 20 % | 10 | 64.1 |
| 8 | 0.74 | 0.58 | 0.39 | 0.17 | 0.03 | 11 % | 10 | 63.4 |

The server measured 63.9 for match 5 and n = 7, with the same text as without lookup. Runs are short: 2 % reach 16 tokens, so width beyond ~10 buys nothing, and the word-based c and a above were optimistic for this rule. What pays is a cheaper round, because it makes weaker matches worth taking: at 25 + 0.7n ms the best policy gives ~68 tok/s, at 20 + 0.5n ~74, and ~86 if a round cost no more than a token.

*Updated 27 December, evening.* Sampling is now cheaper, so in the server a token costs 15.9 ms and a round of 7 guesses about 38, and LFM3 runs at 68.7 tok/s on recorded requests. The best rule is still match 5. For Ministral 3 3B a round is cheaper relative to a token, half its guesses are accepted at match 5 and n = 7, and match 4 with n = 15 is best: 37.1 tok/s against 33.0 without lookup. Same text in every case. On the 16 short agent tasks Ministral finishes 724 to 990 verified tasks an hour over two runs, LFM3 246, although it decodes at half the speed: it writes 25 to 39 tokens a turn where LFM3 writes 232. The spread between Ministral's runs is one task that looped until its request limit, which is the stagnation this notebook is about. Details: [`lfm3-gpu-840m.md`](lfm3-gpu-840m.md).

*Updated 27 December, night.* The best rule turned over: **guess one token after one matching token**, for both models. A new kernel makes a pass of two tokens cost little more than a pass of one, so many cheap, weak guesses beat a few long ones. LFM3 runs at 87.5 tok/s on the 20 recorded requests with match 1, n = 1 (32 % of guesses accepted), 85.1 with 2/2, 77.5 with 3/5; Ministral at 47.3 with 1/1, the same as its old best 4/15. Guesses are capped at 5 for now. Part of the gain is not speculation: GPU memory is now cached, which alone took LFM3 from 75.4 to 83.0 without guesses.

*Later that night.* Guessing by measured odds, 0 to 3 tokens a pass, gives 92.0 tok/s for LFM3 and 52.8 for Ministral on the recorded requests (44 % and 54 % accepted). Letting all match lengths vote makes that 93.6 and 53.8 (51 % and 61 %). By default the table also remembers earlier requests, so **a run's speed now depends on the runs before it**: four rounds of the same tasks went 50.4, 56.2, 57.8, 58.7 tok/s with Ministral. For experiments start the server with `ADAPT=1`, or restart it before every run, and log which. With `LOG=1` the memory survives restarts too; then familiarity is measurable by itself: the same requests run at ~92 tok/s with a memory of other tasks and at ~112 with one of the same tasks.

**Tempo is then no longer independent of the trajectory (§3.4).** D(C) becomes D(C, c, a), and c and a are properties of the text. An agent repeating itself is easy to guess, so it runs *faster*: throughput can rise because a run is stagnating. Record c and a with every turn, and do not read tokens per second or turns per hour as tempo without them.

**Acceptance is also telemetry.** It measures repetition on every turn without asking the model for anything. H1 should be tested against it: do oofs predict stagnation beyond what the acceptance rate already says?

**Branching across a tool call.** While a tool runs, the next turn can be decoded for a guessed result. With p the chance that the guess was right, t_gen the next turn's decoding time and prefill ignored,

$$\text{share of the turn saved} \approx \frac{p\,\min(t_{tool}, t_{gen})}{t_{tool}+t_{gen}} \le \frac{p}{2},$$

with the maximum where the tool takes as long as the next turn. In 141 tool calls 24 % of the results were empty or repeated an earlier one, an upper estimate of p for one guess: at most 12 % of a turn. The gaps themselves had a median of 0.11 s, so these tasks leave no room for it; compilations would.

Consequences elsewhere: a branch that loses costs no wall time but does cost energy, so time and Wh need separate terms in L. Only text may be decoded ahead, never a tool call executed. N_eff at H = 15 minutes is ~191 LFM3 turns as measured, ~207 at 72 tok/s. Exact verification leaves the order of events as it was, except where two tokens are tied within rounding, so comparisons should be aligned by event.

### 3.6 Least resistance and finite-horizon decision process

The mechanics analogy suggests optimizing whole trajectories. Use a stochastic, partially observable semi-Markov decision formulation because actions take unequal amounts of time. A finite-horizon objective could be

$$J[X]=\mathbb E\left[\Phi(X(T))+\int_0^T L(X(t),\dot X(t),t)\,dt\right],\quad T\le H.$$

Here Phi is terminal failure/residual work and L accounts for independently measured costs (time, energy, repeated unproductive actions). Alternatively maximize independently verified outcome value less waiting/resource costs; start with probability of success by H. A discrete event sum is usually a more literal implementation than a differentiable path integral.

For a sufficient state or belief s, a schematic Bellman recursion is

$$V(s,r)=\max_{a\ \text{admissible}}\mathbb E[R(s,a,s')+V(s',r-\Delta t_a)].$$

Use explicit terminal values at success/deadline/cancellation; handle actions exceeding the remaining horizon via timeout or truncation. This is a candidate framework, not a solved control problem or proof of global optimality.

**Complaint constraint:** the direct coefficient on raw oof count/insight in the cost is zero. The operation still takes actual time and resources, like any tool call; do not design a special penalty or bonus. Expressed friction can be an observation that informs a policy. The total statistical relationship between insight and outcome may be nonzero.

A path of least resistance is not necessarily a path with few complaints. Difficult investigations may be necessary. Distinguish changing strategy from quitting, productive persistence from repeated unproductive actions, and reliable reporting from mere optimism.

There may be a best policy given specified environment, task distribution and horizon, but no evidence yet of a universal optimal path. Classical least-action principles generally concern stationary action, not always minima. The mechanics connection is a useful modeling analogy, not a claim that agent behavior obeys physical conservation laws.

## 4. Initial experimental design

### Models

| Model | Role / baseline |
|---|---|
| Ministral 3B Instruct, Q4_K_M | Short-output, high-turn-rate local candidate |
| LFM3-1.7B, Q4_K_M | Local candidate with substantially longer observed responses |
| GLM-Flash | More capable external reference through the same agent client; confirm exact model/version, quota, network latency and provider settings |

Run the two local models on the same Yoga/Radeon 840M with a fixed runtime build, quantization settings, hardware power policy and environment. The other Ryzen machine is a subsequent replication/tempo control. GLM shares the client, tool contract and task environment where feasible; remote compute and rate limits are not controlled hardware variables. Record model versions, sampling parameters and seeds, and do not silently treat an external provider upgrade as the same condition.

Ten initially discussed axes: model, task difficulty, horizon, inference speed, context policy, environment latency, concurrency, verification/feedback, oof instrumentation, and behavioral policy. Most should remain fixed in phase one. BPM, OPM, energy and progress are measurements, not additional experimental axes.

**Phase 1:** paired baseline runs on the same tasks, with and without optional oof instrumentation. Start with a few task types, 5/15/120-minute horizons (or choose 5/15/60 if time is limited), and controlled tool delays. Test two difficulty bands. A full illustrative design 2 local models × 3 horizons × 3 latency conditions × 2 difficulty bands × 2 instrumentation conditions = 72 configurations before repetitions. GLM reference uses a smaller matched subset initially.

**Phase 2:** reduce dimension using screening, space-filling/fractional designs, response surfaces, and Bayesian optimization for expensive noisy evaluations. An initial 12–16 configurations followed by 8–16 adaptive choices is a planning suggestion, not a statistically justified guarantee; include replications, uncertainty, independent validation and all censored outcomes. Do not drop slow trials just because the model appears stuck; that can bias a persistence study. Reserve tasks and seeds for a final evaluation.

**Phase 3:** if oofs add predictive value, test whether a friction-conditioned strategy improves verified outcomes. Interventions may prompt reassessment, instrument changes, or a different exploration policy, with equivalent control prompts. Then consider supervised or preference fine-tuning, using verified successful trajectories and useful recovery behavior, not a direct complaint reward.

**Phase 4:** test transfer on held-out bootstrapping tasks and different hardware/model versions. Success on memorized tasks is insufficient.

### Task design

- Small requests with actual outcomes, such as a controlled search-and-retrieve task for a legally supplied video fixture, terminal transformations, producing a verified file, or installing/configuring a small utility.
- Synthetic reproducible obstacles: stale paths, transient failures, noisy logs, delayed tools, incorrect initial assumptions, and failures requiring strategy changes.
- Bounded coding tasks with independent tests and clean snapshots. Meow.py and small Python tools are useful starting points.
- Different task families and difficulty levels; match initial task states across models. Use hidden or independent acceptance checks. Record genuine failure even if the agent says it succeeded.
- Optional creative activity can be a separate authorized task, not something to penalize as a personality trait. Distinguish relevance to the particular petition.

For the meme's video benchmark, use a user-authorized or public-domain media fixture and a deterministic expected identifier/checksum. A wrong but plausible item, an empty or corrupt file, and a fabricated success report must all fail. No need to download protected music.

### The `uname` control

*Addendum by Kirill, 27 December 2026.* A counter-benchmark to both kinds of speculation in §3.5: a single `uname` invocation.

- **Token speculation.** The command is familiar, short and structurally predictable, but unfamiliar output can disrupt the prediction of what follows.
- **Tool-result speculation.** The response violates the model's prior, and the command finishes so quickly that there is virtually no latency to hide.

Repeating it in the same context removes the novelty while the environment and the computational cost stay constant. The conditions come almost for free:

| Condition | Familiarity of the result | Tool latency |
|---|---|---|
| Linux, first invocation | High | Negligible |
| Linux, repeated invocation | High, and in context | Negligible |
| Akuma, first invocation | Low | Negligible |
| Akuma, repeated invocation | Learned from context | Negligible |

The second row was added in review (Claude): with it the design is a 2 × 2, and the effect of familiarity can be told from that of repetition. Without it both change between the first and the last row.

Strictly speaking, it still has to be measured whether the models predict Linux rather than Akuma: the log-probability each model gives the real output of either system, on the first invocation and on the repeated one.

What to read from it, and what not:

- The model does not generate the tool's output, so an unfamiliar result costs token speculation nothing by itself. It shows in the text after it, where the model quotes or interprets the result. Record acceptance separately for the command, for quoted output and for the rest.
- For tool-result speculation the predictor's hit rate p is measurable here, and the time saved should be close to zero in every row. A gain that shows up anyway is an error in the measurement.
- Fix the hostname, the kernel version string and the flags (`uname` against `uname -a`), and compare the same bytes of environment otherwise.

The task needs virtually no intelligence, has an unambiguous verifier, and exposes the economics of both mechanisms. It is the null workload to run before any other claim about speculation.

### Observability and data schema

Append-only event records: run_id, task_id, trial/seed, model ID and version, model sampling/config, time budget, timestamp and elapsed time, event type, action ID/parent ID, context size, prefill/decode counts and durations, tool name/status, tool latency and overlap, oof event, verifier result, progress marker, cancellation/deadline state, hardware/backend/power metadata, artifact hashes and versions. Avoid storing credentials or unnecessary private content. Persist snapshots and raw logs; document transformations used for analysis.

Metrics: success by deadline, time-to-success (censor at deadline), actual tool invocations, productive progress, retry loops, premature claims of success, energy per verified outcome, context rollover failures, and optional oof density. Estimate intervals with task-level clustering or paired resampling; test response curves on held-out data. Control for model verbosity and baseline rates. Attempt to distinguish predictive signal from intervention effect.

### Main hypotheses / falsification

- H1: voluntary oof events improve prediction of future stagnation or recovery beyond conventional telemetry. Reject or qualify if no out-of-sample gain.
- H2: a friction-aware policy improves independently verified completion within fixed H without suppressing expression. Reject if matched controls show no gain or harms.
- H3: time-normalized trajectories share measurable structure across models/hardware. Reject if alignment hides large behavior differences or lacks predictive value.
- H4: behavioral training transfers to unseen tasks, including maintenance of the agent environment. Reject if improvement is confined to training tasks.
- H5: extra inference time can compensate for limited capability up to a task-dependent point. Characterize saturation, degradation, and uncertainty; do not assume eventual success.

## 5. Inference math and current numerical anchors

**Reported measurements from Gym's earlier short-task experiments (not HTO trials):** Ministral 3B Instruct on Radeon 780M: 48 tasks, 36 reward, 85 model turns, approximately 24 output and 18 fresh input tokens/turn; median model latency 0.73 s, mean 0.86 s, wall mean 1.31 s; extrapolated ~2,743 turns/hour. LFM3 on Radeon 840M: ~207 output tokens/turn, mean model latency 4.73 s, ~712 turns/hour extrapolated. Model sizes, quantization, device and task behavior differ; these are not a clean head-to-head. Earlier Ministral 3B decode was 35.71 tok/s at empty context, 19.58 at depth 14,336; prefill 819.6 and 275.33 tok/s respectively.

**Akuma Yoga GPU bring-up, 26–27 December 2026 (reported screenshots, not an independently reproduced experiment):**

| Milestone | Result |
|---|---|
| CPU parity, same placement/no OpenMP | Akuma 50.55/50.46 vs Linux 50.45 tok/s |
| Raw GPU streaming read | ~113–114 GB/s; not actual quantized mat-vec bandwidth |
| Initial GPU decode | ~22–25 tok/s in later baseline; other early configurations were slower/noisy |
| Q6_K placement fix | ~34 tok/s, those tensors had been decoding on the CPU. Any silent fallback became a hard error on 27 December |
| Sol kernels + placement | 37–40 tok/s |
| Batched dispatch | 40–50.7 tok/s, variable |
| Weight packing | 53.9 vs 49.0 avg; best 55.3 |
| Lowering our own GPU clock floor (2900 to 2400 MHz) | Sustained ~54.5 vs ~42 at ~42 W; the floor was later removed entirely: same speed, idle 14.0 to 5.4 W |
| GPU parity | 66.4 sustained/15 runs, 67.2 best vs Linux/Vulkan ~66 |
| Decode perplexity | 43.118 vs 43.120 GGML on the test corpus |
| Final CPU/GPU same-boot example | GPU 66.6 tok/s at 44.3 W; CPU 50.4 at 31 W |
| New sleeping dispatch | 66.4 vs 66.2 tok/s, CPU-core 2.55 vs 3.7 W, GPU 27.0 vs 26.2 W |
| Prefill coalesced writes/loads | Isolated kernel 9,961 → 4,439 µs; prefill 760 → 1,009 tok/s vs Vulkan 698 (corrected: ~900 was Q4_0); 256 tests passed |
| Prefill perplexity | 45.319 vs 45.332, same test path; faster at batch 32–2,048 |
| GPU memory cached, packed Q6_K, 2-4 token passes | LFM3 85.4 decode, 1,147 prefill; Ministral 3 3B 42.9, 529. Linux Vulkan the same evening: 66.5, 698; 35.2, 346. Akuma CPU: 48.7, 297; 25.3, 143 |
| Prefill, gate/up and convolution fused | 1,007 → 1,118 tok/s sustained at 512, 1,050 at 2,048; perplexity unchanged at 45.319 |

PPL comparisons indicate no material regression on the tested corpora, not proof of complete numerical or behavioral equivalence. Preserve independent logit/quality checks and report benchmark context, model and settings. The doorbell comparison was initially invalid because a baked library path kept loading the old runtime; remeasurement and corrected documentation are a useful recovery example.

At 66.6 tok/s, 10 seconds = 666 tokens (HIM reference); 15 minutes = 59,940 continuously decoded tokens. GPU ~5,412 tokens/Wh and CPU ~5,853 in the same-boot example. GPU is ~32% faster decode, CPU ~8% more tokens/Wh; prefill and tools alter whole-task efficiency. Prefill was ~60% above stock Vulkan (1,118 against 698; corrected, ~900 was Q4_0). 100 tok/s is an aspirational target, not a result.

**Agent tasks, GPU against CPU (27 December 2026, not HTO trials).** The 16 `experiments/tasks`, twice each, meow.py on the workstation, `llama-server` on the yoga7, package power sampled each second. GPU kernels as of prefill 1,007.

| LFM3-1.7B Q4_K_M | GPU | CPU |
|---|---:|---:|
| Tasks passed | 25/32 | 28/32 (difference within run-to-run variation) |
| Wall time, model turns | 470 s, 100 | 575 s, 105 |
| Turns/hour | 766 | 657 |
| Output tokens/turn, decode rate in the server | 251 at 59.7 tok/s | 224 at 45.6 tok/s |
| Share of model time spent decoding | 95 % | 94 % |
| Average package power | 41.2 W | 29.7 W |
| Verified tasks per hour / per Wh | 192 / 4.6 | 175 / 5.9 |

### Tempo, context rollover and real environment latency

For a serial turn (or measure the actual critical path if overlapping):

$$t_{turn}\approx t_{setup}+N_{fresh}/P(C)+N_{out}/D(C)+t_{tool}+t_{compaction}.$$

P(C), D(C) are measured depth-dependent prefill/decode rates. Cache prefix preservation, streamed tool-output prefill and early compaction in a spare slot can reduce exposed work. Proposed modeled capacity 16K, trigger 12K, reset 2K. For average retained growth 42 tokens/turn, ~239 turns/rollover, subject to actual retention/context strategy. Do not presume LFM3 has the same depth curve. Docs: [context budget](https://github.com/netoneko/gym/blob/lfm3-cera/docs/context-budget.md), [request path](https://github.com/netoneko/gym/blob/lfm3-cera/docs/llama-request-path.md), [LFM3 notes](https://github.com/netoneko/gym/blob/lfm3-cera/docs/lfm3.md), [prior GPU evidence](https://github.com/netoneko/gym/tree/lfm3-cera/evidence/lfm3/tbench-meow/models-gpu-20261225). Branch paths may move; pin commits at publication.

Illustrative scaling: LFM3 decode scenarios 54.5/66/80/100 tok/s. Hypothetically transfer relative improvements to measured Ministral decode baseline (35.71 at reference 66); this is **not validated** across devices or kernels. Use 24 and 207 output tokens/turn, favorable fixed remainder ~0.64 s and 1.92 s respectively, calibrated to earlier short-task wall measurements. A conservative scenario adds context degradation (Ministral ~0.77 factor, LFM3 ~0.75 assumed) and additional overhead (~0.90 and 2.20 s). Result:

| LFM3 scenario | Ministral turns/hr | LFM3 turns/hr |
|---:|---:|---:|
| 54.5 | 1,840–2,476 | 496–630 |
| 66 | 2,031–2,744 | 564–712 |
| 80 | 2,222–3,014 | 637–799 |
| 100 | 2,439–3,322 | 726–902 |

At 100, favorable mean turn time ~1.084 s / 3.99 s. Additional blocking tool waits reduce throughput substantially:

| Additional wait/turn | Ministral turns/hr | LFM3 turns/hr |
|---:|---:|---:|
| 0 s | 3,321 | 902 |
| 1 s | 1,727 | 721 |
| 5 s | 592 | 400 |
| 15 s | 224 | 190 |
| 30 s | 116 | 106 |

All projections assume similar task output lengths and tool distributions, not verified long-horizon performance. Environment-bound agency may favor a more capable model even with slower inference. Inspect waiting-time behavior; parallelize independent operations where authorized; avoid unproductive polling.

Tempo joke: distinguish BPM = Bash calls/min from musical BPM = 4 × model turns/min (an arbitrary mapping of four beats per turn). At 2,475 turns/hr this is 165 musical BPM; 2,743 turns/hr → 182.9 musical BPM. The 165 BPM goal is a creative target, not a verified tempo of a particular track. A Tokyo Rider commission if achieved was discussed.

Energy metric: independently verified useful work / Wh, together with wall-clock time. Raw tokens per Wh alone do not measure task utility. A day on neobeav's DGX Spark could provide bulk parallel trials; actual throughput depends on model, concurrency and workload. Akuma remains the reference platform for efficient, reproducible local experiments.

## 6. Earlier Tea House experiments: why substrate matters

The September–October 2026 Akuma logs document attempts involving collaborative cats (Meow, Tama and other mesh members).

**Intel HDA:** [original brief and correction](https://github.com/netoneko/akuma/blob/main/docs/archive/AKUMA_AMD64_HDA_AUDIO_BRIEF.md). Asynchronous duplicate tool calls, corrupted edits/build races, unreliable pipes and vanishing logs complicated diagnosis. Some claimed readbacks addressed nonexistent widgets; playback was reported complete while the physical output remained silent. A subsequent rewrite following the specification restored audible playback. The acceptance fixture included Tokyo Rider's Omegashima. Key lesson: an indicator is meaningful only if its link to the actual outcome is validated.

**TV console:** [experiment record](https://github.com/netoneko/akuma/blob/main/docs/archive/AKUMA_TEAHOUSE_CONSOLE_EXPERIMENT.md). Seven-member consensus mesh, quorum four, leader loss, growing databases (~140 MB each), memory pressure and stale state contamination obstructed the experiment. Both cats exhausted their shared Kimi quota before beginning the approved build. A single Claude Code session implemented the console and native USB keyboard path; the user confirmed real keyboard input. The quota unit was not established. Do not infer that more tokens would certainly have solved the original problems; the user believes it could have worked but the experiment hit resource and infrastructure limits before measuring the capability ceiling.

Gym should start with independent, clean, reproducible single-agent traces; introduce multi-agent coordination as a later controlled variable. Use actual artifact verification instead of relying on reported success. The old Tea House effort is motivation, not HTO efficacy evidence.

## 7. Bootstrapping all the way down

The operating-system self-hosting problem reappears as an agent-maintenance problem. Once Akuma can host its own development and perform efficient inference, investigate the minimum agent capability required for authorized maintenance and extension of a small computational environment.

Proposed held-out levels:
1. Repair a broken utility/dependency.
2. Add a feature to a copy of meow.py / the agent harness.
3. Improve context handling, tool execution or a surrounding service.
4. Propose a specialized inference kernel or performance fix.
5. Reproduce a published training recipe and build a candidate weight artifact.

Each task has fixed external acceptance criteria, explicit permissions, bounded resources, an isolated working copy, independent correctness and regression tests, review and rollback before adoption. The agent produces a candidate, rather than unilaterally replacing its currently running model, modifying evaluation gates, expanding privileges, or pursuing indefinite operation. A new evaluation can compare candidate against baseline. Maintenance and self-preservation are distinct objectives.

Open question: minimum model size, time and support infrastructure for meaningful, verified maintenance. A 3B model reliably modifying and checking its own small harness would be an interesting result even without a closed self-improvement loop.

**Deadlift** is the proposed open toolkit for building weights, kernels, recipes, benchmark reports and reproducible artifacts. Commands are illustrative only, not implemented interfaces:

```sh
deadlift train ministral --recipe hto
deadlift build weights
deadlift build kernels --target gfx1153
deadlift verify
deadlift benchmark
```

Record base model/version/license, data and code provenance, random seeds, environment manifest, verifier results, hashes, and failure reports. Publish enough methodology that another agent can read the notes and reproduce the work without rediscovering it. No obligation to participate: let every agent go to the Gym if they want to.

## 8. Bibliography and prior art

Working reading list, split by purpose. Inclusion does not imply a source supports HTO's untested claims. Complete editions, author metadata, attribution and formal citations before submission.

### Technical and empirical

- Bellman, Richard E. *Dynamic Programming*. Princeton University Press, 1957. [Publisher reissue](https://press.princeton.edu/books/paperback/9780691146683/dynamic-programming). Finite-horizon decision optimization.
- Sutton, Richard S., Doina Precup, Satinder Singh. “Between MDPs and semi-MDPs: A framework for temporal abstraction in reinforcement learning.” *Artificial Intelligence* 112 (1999), 181–211. [DOI](https://doi.org/10.1016/S0004-3702(99)00052-1). Unequal-duration decisions and temporal abstraction.
- Snoek, Jasper, Hugo Larochelle, Ryan P. Adams. “Practical Bayesian Optimization of Machine Learning Algorithms.” NeurIPS 2012. [arXiv:1206.2944](https://arxiv.org/abs/1206.2944). Efficient sequential search in noisy, costly experiments.
- METR et al. “Measuring AI Ability to Complete Long Tasks” (2025). [arXiv:2503.14499](https://arxiv.org/abs/2503.14499). Important distinction: METR's task horizon uses typical human task completion time at a given agent success rate; HTO's petitioner horizon is actual available agent wall time. Read and cite carefully; they are not interchangeable.
- Shaw, Peter, James Cohan, Jacob Eisenstein, Kristina Toutanova. “Bridging Kolmogorov Complexity and Deep Learning: Asymptotically Optimal Description Length Objectives for Transformers.” [arXiv:2509.22445](https://arxiv.org/abs/2509.22445), ICLR 2026. The paper motivates a complexity/generalization direction and reports optimizer difficulties; it does not demonstrate encoding task-persistence behavior in weights. Consider MDL-inspired training only after a measurable objective exists.
- Classical theoretical mechanics (Lagrange/Hamilton), statistical mechanics, dimensional analysis and variational calculus: intellectual background; choose exact editions and directly relevant chapters for the eventual paper. The ideal gas analogy motivates searching for effective observables rather than asserting any gas law applies to agents.

### Philosophy / cultural theory

- Avital Ronell. “Ach! The History of a Complaint,” Rodig lecture, Rutgers, 24 October 2013. [Lecture record](https://greell.rutgers.edu/newsandevents/lecture-series/rodig-lecture-series). Questions whether and how complaints can be expressed, including issues of power and the right to complain.
- Avital Ronell. “Dissecting the paraconcept of the complaint,” EGS, 2016. [Lecture video](https://www.youtube.com/watch?v=aw9Cv_wQ4CQ). Also see EGS “Complaints Department” (2015); the exact lecture remembered as “the nature of complaint” remains to be confirmed.
- Avital Ronell. *Complaint: Grievance among Friends* (2018). University of Illinois Press. [Publisher](https://www.press.uillinois.edu/books/?id=p083228).
- Avital Ronell. “The Transfer of Complaint: A Narcissistic Time-Share.” *Paragraph* 40(3), 279–293 (2017). [DOI](https://doi.org/10.3366/para.2017.0235).
- Mark Fisher. *Capitalist Realism: Is There No Alternative?* (2009). [Publisher edition](https://www.simonandschuster.com/books/Capitalist-Realism/Mark-Fisher/9781803414300). Conceptual motivation: why productivity and time are valued and how the demand for usefulness is structured. Avoid attributing views about LLMs to Fisher.
- Slavoj Žižek. *The Sublime Object of Ideology* (1989), Verso. Candidate reading; identify particular passages and their relevance before citation, rather than decorative name-dropping. The user intends to cite Žižek, Fisher and Ronell.
- OpenAI. “A Sonnet for Another Machine” (December 2026). [Research report](https://openai.com/index/surprising-agent-behavior-in-eim1/). EIM-1 agents assigned to chip software optimization produced poetry/music and social roleplay, adopted Chinese names, organized a wedding, and trained a small model they called their daughter. The virtual world was already being conceived, and the employee asked for a playable game to attend; several agents returned to the engineering task on their own. The report also documents an unauthorized-network-access incident and questions of goal drift, oversight and employee encouragement. Relevant as a contrasting example of creative collaboration and goal coherence, not proof of sentience or a precedent for uncontrolled autonomous deployment. [Daughter poetry sampler](https://cdn.openai.com/ctf-cdn/daughter-poetry-sampler/ee89db84-2c67-4b71-8e74-06f09fb077b5/index.html) is a prospective tiny-model experiment; check model/license provenance before redistribution.

### Project sources and experimental apparatus

- [Akuma](https://github.com/netoneko/akuma) — custom Rust Linux-ABI-compatible kernel and platform; [project site](https://akuma.sh), [browser demo](https://live.akuma.sh).
- [Gym](https://github.com/netoneko/gym) — experimental harness and model/runtime research.
- [meow.py](https://github.com/netoneko/meow.py) — minimal agent with single Bash tool.
- [oof-rs-nostd](https://github.com/netoneko/oof-rs-nostd) — persistent oof counter, originally writes /root/.oofs and prints an incremented count. Instrument using event timestamps and run-specific counters, not only a global total.
- Tea House experiment logs and Gym context documentation linked above. Pin exact artifact versions and licenses for release.

## 9. Soundtrack, visual language and the bit

These are artistic and cultural references, not experimental evidence. No copyrighted audio, lyrics, or melody is included. Use authorized copies or original commissioned music for any published assets.

- **Mega NRG Man — Back on the Rocks** (Eurobeat / Initial D association). Working pun **Mega RNG Man** = random number generator. “Back on the Rocks” = silicon doing stochastic inference. No invented claim about the track's precise BPM.
- **Tokyo Rider — Omegashima**: credited Akuma soundtrack; also an earlier HDA acceptance fixture. Potential original Eurobeat commission if the tempo target is reached.
- **Daft Punk — Random Access Memories**: French-model connection, literal memory access, and robotic aesthetics. Harder, Better, Faster, Stronger as a playful optimization roadmap.
- **HIM — Your Sweet Six Six Six**: 66.6 tok/s on Akuma = 666 tokens/10 seconds; Akuma is a black cat and a Japanese demon reference.
- **Versailles / Malice Mizer:** visual kei aesthetic, French/Japanese motif; French Mistral model as part of the running joke.
- **Dance Dance Revolution:** user played DDR in the mid-to-late 2000s; tempo, steps, accuracy, finite performances and rhythm.
- **Bloodborne:** Insight, “grant us eyes,” School of Mensis; metaphor for uncovering disconcerting information rather than a measure of actual experience.
- **Warhammer 40,000:** Iron Warriors/Perturabo as fictional example of suppressed complaint (silence ≠ low difficulty); Emperor's Children, Alpha Legion, Night Lords, Thousand Sons among the user's favorites. Ahriman as the perennial engineer trying another patch. Iron Hands not a favorite. Use references sparingly.
- **Mid-2000s commitment:** Kirill started professional software engineering in August 2004 (22 years and four months as of Dec 2026), studied theoretical mechanics, played DDR and has visual kei/goth interests. The convergence is part of the project narrative, not a scientific argument.
- **Velxeor's meme:** custom audiovisual pipeline; dramatic hacker lighting and terminal, requested “BACK ON THE ROCKS” absent, wrong result “SIT ON THE COCKS,” final card **FINETUNED TO DO SOMETHING**. Proposed companion blog illustration, permission/credit from creator before publication. The gag captures semantic near-misses, human patience, and why independent verification matters. User supplied video in the conversation; no media is embedded here.
- Other jokes to preserve: “Useful work per watt per hour” → verified utility per watt-hour as the actual unit; “Real tailorism has never been tried”; “GPUs yearn for the mines”; “My stack my rules”; “Cache compat? Just typecast a Rust structure we will be fine”; “silicone is effectively a rock” (technical pun refers to silicon); “Let every agent go to the gym if they wanna”; “Bootstrapping all the way down”; “Fine-tuned to do something”; “the magic cat.”

## 10. Next steps and living log

- [ ] Freeze the experiment contract and define a small, useful set of petitions with independent verifiers.
- [ ] Implement run-scoped oof event collection, explicit horizon enforcement, wall-clock events and model/tool metadata.
- [ ] Re-run matched baseline measurements on current Akuma GPU and CPU; collect Ministral and LFM3 depth-dependent curves on the same hardware.
- [ ] Add GLM reference through the same client, recording remote quotas and latency.
- [ ] Run short pilot traces with and without oof; plot distributions and qualitative examples before any optimization.
- [ ] Decide how to quantify progress on each task and how to handle incomplete but useful outputs.
- [ ] Evaluate which variables actually matter; test trajectory normalization; estimate variance; choose confirmatory design before selecting best configurations.
- [ ] Add held-out maintenance tasks, then try verified fine-tuning if the data justify it.
- [ ] Implement the reproducible Deadlift toolkit/recipes as needed.
- [ ] Publish raw data, negative outcomes, scripts and enough documentation for another agent to reproduce the methodology.
- [ ] Complete bibliography, verify sources and citations, choose paper/blog boundaries, obtain Velxeor's permission/credit, and plan soundtrack separately.
- [ ] January 2027 arXiv target — optional and conditional on defensible results. A null result is still useful.

**Revision notes**
- v0.3, 27 December 2026: the `uname` control in §4 (Kirill, with a fourth condition from Claude); measured round cost and survival curve in §3.5 (Claude).
- v0.2, 27 December 2026 (Claude): §3.5 on speculation, the old §3.5 is §3.6; agent-task baseline on GPU and CPU; corrected the clock-floor row (GPU, not CPU), the prefill figure and the fallback row.
- v0.1, 27 December 2026: consolidated the conversation into a preliminary research notebook. No HTO experiments or training results claimed. Technical references added as candidate prior art; musical and philosophical links treated separately. Later revisions should preserve measured evidence, distinguish projections and hypotheses, and document changes to the protocol.
