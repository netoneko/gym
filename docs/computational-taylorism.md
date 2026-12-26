# Inference BPM and Computational Taylorism

## 1. Motivation

While investigating inference performance on Akuma and the Yoga 7, we discussed moving beyond traditional
tokens-per-second benchmarks toward measuring the sustained productivity of autonomous agents.

The eventual objective is to optimize the complete computational stack:

- Kernel and scheduler.
- Memory management.
- GPU and NPU drivers.
- Inference kernels and quantization.
- Context management.
- Agent orchestration.
- Model weights and learned task-running behavior.
- Energy consumption.

Since we control almost every layer of the stack, we can optimize them jointly rather than treating their individual
limitations as immutable.

My stack, my rules.

## 2. BPM: Bash Per Minute

Introduce BPM as an informal, workload-facing inference performance metric.

Distinguish between:

- **TPM:** agent turns per minute.
- **BPM:** Bash tool invocations per minute.
- **Musical BPM:** four beats per agent turn, for sonification purposes.

These are not necessarily equivalent, since a turn may contain zero or multiple tool calls.

The underlying idea is to measure how frequently an autonomous agent performs meaningful operations rather than merely
how quickly it generates text.

## 3. Existing measurements

The Gym repository contains relevant experimental results on the `lfm3-cera` branch (now merged into `main`).

Aggregating the recorded short shell-task runs gives approximately:

| Model | GPU | Median turn | Turns/hour |
|---|---|---:|---:|
| Ministral 3B Instruct Q4_K_M | Radeon 780M | 0.73 s | 2,743 |
| Ministral 3B Reasoning Q4_K_M | Radeon 780M | 0.70 s | 2,689 |
| Ministral 8B | Radeon 840M | 2.39 s | 920 |
| LFM3 1.7B Q4_K_M | Radeon 840M | 3.41 s | 712 |

These hourly rates include tool execution and are extrapolated from short benchmark tasks, not demonstrated hour-long
autonomous sessions.

The Ministral 3B runs generated approximately 24–25 tokens per turn, whereas the LFM3 runs generated approximately 207
tokens per turn.

This illustrates why raw generation throughput is insufficient as a productivity metric.

Current LFM3 Vulkan performance on the Yoga 7 under Linux is approximately:

- Prefill: 900 tokens/s.
- Decode: 66 tokens/s.

Ministral 3B on the Radeon 780M:

| Occupied context | Prefill t/s | Decode t/s |
|---|---:|---:|
| Empty | 819.6 | 35.71 |
| 14,336 tokens | 275.33 | 19.58 |

## 4. Context management architecture

The design already documented in Gym ([context-budget.md](context-budget.md),
[llama-request-path.md](llama-request-path.md)) uses two inference slots:

- An active conversation slot.
- A background preparation slot.

During normal execution, the client preserves the existing prefix cache and prefills only newly appended tokens.

While tools execute, the otherwise idle inference engine can incrementally prefill streaming tool output.

As the active context approaches its compaction threshold:

1. Start summarizing the conversation on the spare slot.
2. Construct a compacted conversation containing the summary and relevant recent history.
3. Prefill the compacted conversation.
4. Append any remaining tool results.
5. Switch active slots.
6. Reuse the previous slot for the next compaction.

The intended result is a context rollover with minimal foreground interruption.

The proposed context configuration is:

- Allocated context: 16–24K tokens.
- Compaction threshold: 12–20K tokens.
- Post-compaction context: approximately 2K tokens.

A 16K window, 12K compaction threshold, and 2K reset were selected for the initial mathematical model.

## 5. The mathematics

Define the following variables:

```
C0       = occupied context after compaction
Cmax     = compaction threshold
p        = average new input tokens per turn
g        = average generated tokens per turn
P(c)     = prefill throughput at context depth c
D(c)     = decode throughput at context depth c
Ttool    = average tool execution time
Troll    = foreground-visible rollover latency
N        = turns per context cycle
```

### Context growth

```
ΔC = p + g
N ≈ (Cmax - C0) / ΔC
```

For integer turn counts, use the ceiling when compaction triggers upon reaching or exceeding the threshold.

Using the measured Ministral workload:

```
p    ≈ 18
g    ≈ 24
ΔC   ≈ 42
C0   = 2,000
Cmax = 12,000
N    = ceil(10,000 / 42) = 239 turns per rollover
```

This assumes short shell-task behavior persists. Larger tool outputs or reasoning-heavy requests will increase context
growth.

### Context as a periodic function

For the simplified fixed-growth model:

```
C(n) = C0 + ΔC × (n mod N)
```

This produces a sawtooth waveform: context grows gradually and resets at each compaction.

Generation throughput follows an approximately inverted sawtooth, because decode performance declines as occupied
context increases and recovers after compaction.

### Throughput as a function of context

An initial linear approximation using the Ministral measurements:

```
D(c) = 35.71  - (35.71  - 19.58)  × c / 14336
P(c) = 819.60 - (819.60 - 275.33) × c / 14336
```

This is interpolation, not an established physical performance law. Replace it with an empirically measured curve.

The model predicts approximately:

| Context | Decode speed |
|---|---:|
| 2K | 33.5 t/s |
| 6K | 29.0 t/s |
| 10K | 24.5 t/s |
| 12K | 22.2 t/s |

### Turn latency

Without overlapping execution:

```
Tturn(c) = p/P(c) + g/D(c) + Ttool
```

If incremental prefill can overlap with tool execution:

```
Tturn(c) ≈ max(Ttool, P_overlap_time)
           + P_remaining_time
           + g/D(c)
           + T_runtime_overhead
```

Background summarization and compaction must also account for resource contention with foreground inference.

### Average latency over a context cycle

Discrete formulation:

```
Tavg = (Σ Tturn(C(i)) + Troll) / N        for i = 0 ... N-1
```

Continuous approximation:

```
Tavg = 1/(Cmax - C0) × ∫[C0..Cmax] (p/P(c) + g/D(c) + Ttool) dc  +  Troll/N
```

The continuous formulation assumes uniform context growth and no overlap. The discrete formulation can incorporate
more realistic timing and scheduling.

### Agent productivity

```
Turns/hour = 3600 / Tavg
TPM        = 60 / Tavg
BPM_bash   = average bash calls per turn × TPM
```

Potential sustained Ministral throughput:

- 1,900–2,700 turns/hour.
- 15,200–21,600 turns per eight-hour session.

These are projections, not measured sustained performance.

## 6. Optimal context size

The compaction threshold should become an optimization variable.

Small context windows:

- Faster attention and generation.
- Lower KV-cache memory consumption.
- More frequent compactions.
- Greater risk of information loss through repeated summarization.

Large context windows:

- More retained information.
- Fewer compactions.
- Slower generation.
- More expensive cache reconstruction.

Find the context threshold that maximizes verified productivity:

```
Cmax_optimal = argmax over Cmax of UsefulWorkPerHour(Cmax)
```

The optimal threshold depends on:

- Model architecture.
- GPU and memory bandwidth.
- KV-cache precision.
- Reasoning verbosity.
- Tool-output size.
- Summary quality.
- Available background computation.
- Energy consumption.

It need not be a power of two.

## 7. Useful work per watt per hour

Ultimately, optimize useful work rather than raw tokens or unproductive agent activity.

Define verified work as successful, externally validated task completion. Optionally weight tasks by complexity or
value.

```
UsefulWork        = Σ reward(task_i)
UsefulWorkPerHour = UsefulWork / elapsed_hours
Energy_Wh         = ∫ Power(t) dt / 3600        (power in watts, time in seconds)
```

The primary efficiency objective is:

```
Efficiency = UsefulWork / Energy_Wh
           = UsefulWorkPerHour / AveragePower_W
```

Equivalent units: verified work per watt-hour, or verified work per watt per hour.

Also measure:

- Successful tasks per hour.
- Useful tool calls per hour.
- Generated tokens per successful task.
- Energy per successful task.
- Compaction failures and lost task information.
- Time spent generating unnecessary reasoning.
- GPU utilization and memory throughput.
- Idle accelerator time.
- Foreground-visible rollover latency.

A model generating 35 tokens/s can be much more productive than one generating 70 tokens/s if it requires
substantially fewer tokens to accomplish the same task.

Real Taylorism has never been tried.

## 8. Implications for Akuma's GPU driver

The GPU driver should eventually support experiments with:

- Persistent GPU allocations.
- Reusable command buffers and compute pipelines.
- Efficient synchronization and minimal CPU/GPU round trips.
- Separate prefill and decode scheduling.
- Multiple concurrent inference sessions.
- Background compaction.
- Cache residency and ownership transfer.
- Zero-copy or low-copy shared inference state.
- Independent power and performance measurements.

An additional research direction is heterogeneous execution:

```
NPU: prefill and/or lightweight controller inference
GPU: autoregressive decoding
CPU: tools, orchestration and operating system
```

The NPU's prefill capabilities may be considerably more useful than its decode throughput.

Since Akuma controls memory management and Gym may ultimately control the inference engine, a common inference-state
ABI could permit efficient device handoff.

In the immortal words of the project's benevolent dictator:

> Cache compatibility? Just typecast a Rust structure, we will be fine.

In practice, establish compatible layouts, synchronization, ownership, quantization and device coherency.

## 9. Sonification: the inference wave

The periodic increase and compaction of context produces a computational waveform:

```
Context grows
    → generation slows
    → context reaches threshold
    → compaction and rollover
    → generation accelerates
    → repeat
```

This resembles a heartbeat or repeating musical phrase.

Assign four musical beats to each agent turn:

```
Musical BPM = 4 × turns/minute = 240 / Tavg
```

At 2,743 turns/hour: 45.72 turns/minute, 182.87 musical BPM.

At 2,475 turns/hour, the system operates at exactly 165 musical BPM. That is Eurobeat territory.

The inference telemetry itself could drive a musical visualization:

- Prefill: rising arpeggios.
- Decode: rhythmic progression.
- Context accumulation: progressively decreasing tempo.
- Compaction: breakdown and transition.
- Rollover: acceleration and synth drop. The context is reset and the agent is *Back on the Rocks*, as the
  Eurobeat classic has it: the sawtooth's rising edge.

If these sustained numbers are achieved, commission an original track from Tokyo Rider, whose album *Omegashima* is
already the official Akuma OS soundtrack.

Working title: **CONTEXT OVERDRIVE — Computational Taylorism**.

GPUs yearn for the mines.

## 10. Suggested follow-up

Once the GPU driver supports reliable inference:

1. Measure prefill and decode at occupied context depths from 0 to 24K.
2. Measure power consumption independently for each phase.
3. Test two-slot background inference and compaction.
4. Establish a fitted performance model for each backend.
5. Simulate different context thresholds and agent workloads.
6. Run verified autonomous tasks over extended sessions.
7. Compare predicted productivity against observed productivity.
8. Optimize agent behavior and model weights to reduce unnecessary generation without sacrificing success.
9. Produce context, generation-throughput, power and BPM waveforms from actual telemetry.

Candidate long-running verification tasks (verified work, checked from outside the agent):

- Download the Eurobeat track *Back on the Rocks* from YouTube, on Akuma. The agent has to find the video, get or
  build a downloader (`yt-dlp` via `apk`, or by hand), get past format selection and network errors, and extract the
  audio. Verified by the file: present, a plausible duration, decodable audio. It touches search, package
  management, networking, long transfers and media tooling in one task, and the result plays during the rollover
  (§ 9). Keep the copy for personal use, and check the upload's licence before sharing it.

The eventual research question is whether an entire computational system can be optimized jointly for verified
autonomous work per unit of energy.

## 11. What this changes in the Akuma GPU plan (2026-12-26)

The driver work is in akuma's `amdgpu-user` branch (`proposals/AMDGPU_COMPUTE.md`). Read against this document:

- **Decode dominates an LFM3 turn.** About 207 generated tokens are ~3.1 s of the 3.41 s median turn. With the prefix
  cache, a turn prefills only a few hundred new tokens (~0.2–0.3 s at 900 tok/s). Prefill throughput matters for big
  tool outputs and compaction, not for the typical turn.
- **Launch overhead comes first.** Decode steps and small incremental prefills are both latency-bound: ~60–100 kernel
  launches per step. The driver needs batched submission, then capture and replay of a step's dispatches (one
  indirect buffer, arguments patched): the "reusable command buffers" of § 8.
- **Decode bandwidth decides the zero-copy design.** Weights mapped as scattered 4 KiB pages may lose bandwidth to GPU
  TLB misses where the 2 MiB-fragment `gpumem` block does not. Measure both before choosing between pinning the
  page cache and loading the model into contiguous 2 MiB frames.
- **The same-address shared arena is the base of the state ABI.** A KV cache in memory both the CPU and the GPU map at
  the same address, coherently, makes slot switches and device handoff pointer moves. One split suits this chip: GPU
  for foreground decode (66 tok/s), CPU for background compaction (~50 tok/s).
- **Two slots may not need two GPU queues.** llama-server batches its slots into one decode call. Separate queues with
  priorities only matter for a cross-device split, or to let foreground decode pre-empt a large compaction.
- **Energy is a measured variable.** Clock policy is a trade-off in Wh per task, not "boost to max". Timestamp each
  phase on the GPU next to SMU power readings.
- **Acceptance:** a Gym turn benchmark (median turn, turns/hour on the short shell tasks) against Linux Vulkan's
  3.41 s; decode at depth 0–24K; energy per successful task. llama-bench stays as a regression check.

Order: measure (launch-overhead breakdown, 4 KiB vs 2 MiB bandwidth, clock and power per phase, ggml-hip on Pop as a
baseline); correct (HIP shim plus a ggml patch until `test-backend-ops` passes for LFM3's ops); fast for turns
(batched submission, graph replay, zero-copy weights, clocks tuned for energy); later, the shared KV/state layout for a
CPU background slot, and the NPU.

## References

- Gym context budget and compaction design: [context-budget.md](context-budget.md)
- llama-server request path and cache flow: [llama-request-path.md](llama-request-path.md)
- LFM3 measurements: [lfm3.md](lfm3.md)
- Raw GPU agent benchmark records: [runs/](runs/)
- Native inference runtime research: [INFERENCE_RUNTIME_RESEARCH.md](INFERENCE_RUNTIME_RESEARCH.md)
- Akuma OS: `github.com/netoneko/akuma`, `proposals/AMDGPU_COMPUTE.md`
- Tokyo Rider, *Omegashima*
