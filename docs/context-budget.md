# Context budget for a local agent: an 8k window with compaction

How much an agent task can do on LFM3 1.7B Q4_K_M on the yoga7 (Akuma, natively built llama.cpp, 8 threads) when
the context is capped at 8k tokens, the usable range is about 7k, and the history is compacted when it reaches 6k.
Every number is measured (2026-12-25) unless marked as an estimate; sources at the end.

## The loop

```mermaid
flowchart TD
    S(["Task starts<br/>system prompt + tools + instruction<br/>~250-300 tokens, cached across tasks"]) --> T

    subgraph W["One 8k window (~19 turns, ~2 min model time)"]
        T["Turn: prefill new input<br/>tool output + wrapper, 50-300 tokens<br/>~0.2-1.5 s (cache hit 92-93%)"]
        T --> D["Decode reply<br/>~213 tokens avg (with system prompt)<br/>~5.5 s at 3k depth<br/>(46.7 tok/s at 0 → 38 at 4k → 31 at 8k)"]
        D --> TC{"tool call?"}
        TC -- yes --> X["Run tool<br/>server idle: free compute"]
        X --> G["Context grows ~300 tokens/turn<br/>(2/3 of it preserved reasoning)"]
        G --> C{"context ≥ 6k?"}
        C -- no --> T
    end

    TC -- "no: answer" --> DONE(["Task done"])
    C -- yes --> K

    subgraph K["Compaction (~16-25 s, or ~16 s if prepared in slot 2)"]
        K1["Summarize history<br/>~500 tokens, ~16 s decode"]
        K1 --> K2["Drop old reasoning,<br/>keep summary + recent turns<br/>→ ~2k tokens"]
        K2 --> K3["Prefill compacted prompt<br/>~8 s cold, ~0 s if slot 2 did it<br/>during the tool run"]
    end

    K3 --> T

    L["Latency per turn<br/>median 5-6 s · heavy reasoning ~40 s<br/>ceiling ~65 s (6k → 8k turn)"]:::note
    B["Budget: 10 min ≈ 4-5 windows<br/>≈ 75-90 turns, 4 compactions<br/>limit = summary quality, not time"]:::note

    classDef note fill:#fff8e1,stroke:#c9a227,color:#333
```

## Inputs

Decode and prefill against the context already filled (`llama-bench -t 8 -p 512 -n 64 -d ...`, Akuma, build 05b3348):

| context filled | prefill tok/s | decode tok/s |
|---|---|---|
| 0 | 305 | 46.7 |
| 1k | 293 | 41.8 |
| 2k | 283 | 40.7 |
| 4k | 258 | 38.0 |
| 8k | 209 | 31.0 |

The server matches this curve: 40-41 tok/s at ~2k context, the same as `d2048`. Its own overhead per token
(sampling, detokenize, stop checks, loop) is ~2% (`timings.steps`), so the depth is what slows a long session down,
and the first 1k tokens cost the most (-11%; not yet explained).

From the 64 agent runs on the gym tasks (`docs/lfm3.md`, the meow section):

| per request | with system prompt | without |
|---|---|---|
| output tokens (mostly reasoning) | 213 | 337 |
| new prompt tokens (tool output, wrapper) | 50-300 | same |
| prompt tokens from the cache | 93% | 92.5% |

## Arithmetic

**Context growth per turn.** The chat template preserves reasoning in the history, so a turn adds its output
plus the tool result and wrapper: **~300 tokens** with the system prompt, ~450 without. About two thirds of that
is reasoning. A task starts at ~250-300 tokens (system prompt, tool definition, instruction), which the cache
keeps across tasks.

**One window** (from ~300 tokens to the 6k trigger): ~19 turns with the system prompt (~13 without). Average
depth ~3k, so ~39 tok/s: ~5.5 s of decode per turn and ~0.2-1.5 s of prefill. **~2 minutes of model time per
window**, plus whatever the tools take.

**Latency of one turn at depth.**

| case | prefill | decode | total |
|---|---|---|---|
| typical turn (213 tokens out at ~3k) | ~0.5 s | ~5.5 s | ~6 s |
| heavy reasoning turn (1,100-1,400 out at ~6k) | ~1 s | ~35-40 s | ~40 s |
| ceiling: a turn that fills 6k → 8k (2,000 out at ~32.5 avg) | ~1-4.5 s | ~62 s | ~63-67 s |
| ceiling with the cache lost (re-prefill 6k at ~265 avg) | ~23 s | ~62 s | ~85-90 s |

Decode is nearly all of it; prefill matters only when the cache is lost.

**Compaction** (estimate): a ~500-token summary at ~31 tok/s is ~16 s; prefilling the ~2k compacted prompt cold
is ~8 s, or nothing if a second slot (`-np 2`) prepared it while the last turn's tool ran. **~16-25 s per
compaction.**

**Task budgets.**

| task | windows | turns | compactions | model time |
|---|---|---|---|---|
| small (every gym task: largest reached 3.6k) | 1 | ≤ ~19 | 0 | ≤ ~2 min |
| 10-minute budget | 4-5 | ~75-90 | ~4 | ~1.5 min of it compaction, less with slot 2 |

What limits a long task is whether the summaries keep what it needs, not the time.

## Levers, in order of what they buy

1. **Shorter reasoning.** Decode is 95% of model time and reasoning is most of the output. The system prompt alone
   cut output 37% and wall time 35% on the gym tasks at the same pass rate.
2. **Drop old reasoning at compaction, not every turn.** Two thirds of a turn's growth is preserved reasoning;
   dropping it from the history roughly doubles the turns per window. Doing it every turn breaks the prefix cache
   (templates that strip reasoning do exactly that); compaction rewrites the prefix anyway.
3. **Use the tool's run time.** The server is idle while a tool runs: prefill the tool's output as it streams
   (`max_tokens: 0` requests, cut at newlines so the tokens stay a prefix), and build the compacted prompt in a
   second slot so the switch costs no prefill.
4. **Decode speed at depth.** 46.7 → 31.0 tok/s from 0 to 8k: attention over the context. The per-thread
   compute/barrier stats (`GGML_CPU_THREAD_STATS=1`, [llama-request-path.md](llama-request-path.md)) are for
   finding what of that, and of the gap to the ~70 GB/s the iGPU reaches on the same memory, is recoverable.

## Decisions (2026-12-25)

- **Compaction is a model summary**, run on the idle slot in the background (the two-slot flow). Stripping old
  reasoning and tool outputs was measured and dropped: rewriting the prompt each turn kept missing the prefix cache
  (55 % reuse against 96 % without compaction), and it keeps no record of what was learned.
- **The summary is not shortened to save time.** It is the only memory the model keeps across a compaction. The
  compaction turn's wait is cut instead by starting the summary early (on the spare slot while the conversation
  continues) and by faster prefill: the base and the tail after the switch are about a third of that wait, the
  summary's decode the rest.
- **Target window: 16-24k per conversation**, compacting at ~12-20k, on two slots (conversation + spare for the
  background flow). Estimated at the deep end: decode ~22-28 tok/s, a typical final turn ~15-20 s, a heavy one
  ~40-50 s, a lost cache ~1.5-2.5 min of re-prefill (to be measured at 20k and 24k on the yoga7). 32k is not the
  goal: a lost cache there costs ~3.5-4 min and the model's quality that deep is untested.
- **The q8_0 cache is for K only**: on Akuma (yoga7, Q4_K_M, 14k deep) decode is 17.5 tok/s with f16 K and V, 28.2
  with q8_0 K and f16 V, 24.4 with both q8_0 ([prefill-akuma](../evidence/lfm3/prefill-akuma/llama-bench-20261225T1945.md)).
  Prefill runs on 12 threads (`-tb 12`, +2-6 %), decode on 8.
- **A 16k window needs a q8_0 KV cache**: at 16k, decode is 17.9 tok/s with f16 KV and 25.7 with q8_0 (Q4_K_M, pop;
  [quant-kv.md](../evidence/lfm3/opstats-pop/quant-kv.md)). Lower-bit weights add a few seconds a turn at that
  depth and are taken only if the tbench pass rate holds.

## Sources

- `llama-bench` depth curve: `evidence/lfm3/tbench-meow/llama-bench-depth-akuma.md` (Akuma 42cefd9e, llama.cpp
  fork `akuma` @ 05b3348).
- Agent runs: `evidence/lfm3/tbench-meow/full-20261225T1637/rows.jsonl`.
- Server step timings: `timings.steps` from the fork's llama-server ([llama-request-path.md](llama-request-path.md)).
