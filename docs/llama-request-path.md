# One chat request through llama-server

Where a `POST /v1/chat/completions` spends its time, from the HTTP socket to the CPU thread pool and back. It is
the map for instrumenting the path: each step below is a place to put a timer. The goal is maximum decode speed on
the agent workload, where (measured 2026-12-25) 96-97% of prompt tokens are cache hits and wall time is almost all
decode.

Source: llama.cpp (MIT) at upstream `7c3a2127f`, which is our fork's `akuma` branch
(github.com/netoneko/llama.cpp, `6ce7f2c` = that commit + `cmake/x86_64-akuma.cmake`). Paths are relative to the
llama.cpp root; line numbers are at that commit.

## Request path

```mermaid
sequenceDiagram
    autonumber
    participant C as client (meow.py)
    participant H as HTTP thread<br/>server-http.cpp
    participant R as route handler<br/>server-context.cpp
    participant Q as task queue<br/>server-queue.cpp
    participant L as main loop<br/>update_slots()
    participant X as llama_context<br/>src/llama-context.cpp
    participant G as ggml CPU threadpool<br/>ggml-cpu.c

    C->>H: POST /v1/chat/completions (stream=false)
    H->>R: post_chat_completions (server-context.cpp:6457)
    R->>R: json::parse, oaicompat_chat_params_parse<br/>(server-common.cpp:1540): messages, tools, tool_choice, reasoning
    R->>R: tokenize_chat_prompt (server-common.cpp:1152)<br/>Jinja render of the WHOLE conversation + tokenize it
    R->>Q: rd.post_tasks (handle_completions_impl, :5733)
    R-->>R: rd.wait_for_all (blocks this HTTP thread)
    Q->>L: task picked up by the main loop
    L->>L: slot select by LCP similarity<br/>prompt cache load, get_common_prefix (:4440)
    L->>L: restore context checkpoint if the hybrid state needs it (:4230, :4710)
    loop prefill: only the uncached suffix, n_batch chunks
        L->>X: llama_process(DECODE) (:5093)
        X->>G: graph compute (see per-token loop)
    end
    loop decode: one token per iteration
        L->>X: llama_process(DECODE, 1 token) + llama_synchronize (:5091-5097)
        X->>G: ggml_backend_sched_graph_compute_async
        G-->>X: logits for the last position
        L->>L: common_sampler_sample + accept (:5288-5293)
        L->>L: process_token (:2397): detokenize, stop strings, limits
    end
    L->>Q: send_final_response (:2667)
    Q-->>R: result
    R->>R: update_chat_msg (server-task.cpp:160): parse reasoning + tool calls<br/>build OAI JSON with "timings"
    R-->>C: 200 JSON
```

## One decode step

The loop that sets tokens per second. Everything here runs once per generated token.

```mermaid
flowchart TD
    A["update_slots() iteration<br/>server-context.cpp:3834"] --> B["build batch: 1 token per generating slot<br/>:4142-4290"]
    B --> C["queue_tasks.yield_to_queue<br/>llama_process(DECODE) :5093"]
    C --> D["llama_context::decode<br/>llama-context.cpp:2528<br/>memory init_batch: KV cells, conv/SWA state"]
    D --> E{"graph reusable?<br/>process_ubatch :2193"}
    E -- "yes (normal in decode)" --> F["res->set_inputs(ubatch) :2243<br/>positions, masks"]
    E -- no --> E2["model.build_graph :2207<br/>+ sched alloc"] --> F
    F --> G["graph_compute :2248 → :3545-3565<br/>set threadpool + n_threads<br/>ggml_backend_sched_graph_compute_async"]
    G --> H["ggml_graph_compute ggml-cpu.c:3594<br/>kickoff :3483 wakes workers"]
    H --> I["workers: poll for work :3411<br/>then cond_wait (futex) :3426"]
    I --> J["for each graph node :3332<br/>fused op or ggml_compute_forward :1934"]
    J --> K["ggml_barrier after EVERY node :3360, :591"]
    K -->|next node| J
    K -->|last node| L["logits: ggml_backend_tensor_get_async :2841"]
    L --> M["llama_synchronize :1239<br/>adds to t_eval_us (per-token decode time)"]
    M --> N["common_sampler_sample :5288<br/>penalties, dry, top-n-sigma, top-k, typical,<br/>top-p, min-p, xtc, temperature, dist<br/>+ lazy tool-call grammar once triggered"]
    N --> O["common_sampler_accept :5293"]
    O --> P["process_token :2397<br/>token_to_piece, find_stopping_strings,<br/>n_predict / context / budget checks"]
    P -->|has_next_token| A
    P -->|stop| Q["send_final_response :2667"]
```

What this means for the time per token:

- **Matmul work** (`ggml_compute_forward` on the weight matmuls) is the floor: the 1.02 GiB Q4_K_M weights are read
  once per token. At 45.7 tok/s that is ~50 GB/s.
- **Barriers.** Every node ends in `ggml_barrier`, so a token costs (nodes x barrier) on top of compute, and the
  slowest thread sets the pace of every node. On the yoga's mixed Zen5/Zen5c cores the slowest thread is a Zen5c.
  The node count per decode graph has not been measured yet (`GGML_SCHED_DEBUG=2` prints the graph).
- **Worker wakeup.** Between graphs the workers spin (`poll`, 0-100 levels, `--poll`) then fall into `cond_wait`.
  The futex calls in Akuma's `[PSTATS]` (15-27k per worker in a 65 s llama-bench) are these waits.
- **Graph reuse** is on: decode reuses the built graph (`graphs reused` climbs to 5,720 in the server log), so
  `build_graph` should not appear per token. Check it stays that way (`graph reallocs = 0`).
- **Sampler, `process_token` and the HTTP side** are per-token CPU work on the main thread while the workers wait.

## Measured so far (yoga7, Akuma, LFM3 1.7B Q4_K_M, 8 threads)

| | decode tok/s |
|---|---|
| `llama-bench tg128` (empty context, no sampler, no server) | 45.7 |
| llama-server, `predicted_per_second`, ~2k context | 39.9-41.0 |

The 10-13% between them is what the per-token loop above adds outside the bare graph compute: attention over
the growing context, the sampler chain, `process_token`, and the loop's own bookkeeping. Splitting that number is
the first instrumentation job.

## Instrumentation that exists

| Where | What it gives | How |
|---|---|---|
| response `timings` | `cache_n`, `prompt_n`, `prompt_ms`, `predicted_n`, `predicted_ms` per request | always on; logged by the gym tbench driver |
| server log `print_timing` | per-request prompt/eval time, `tg_3s` rolling rate, `graphs reused`, `graph reallocs` | default log level |
| `/metrics` | Prometheus counters (tokens, time, slots) | `--metrics` |
| `llama_perf_context` | `t_p_eval_us`, `t_eval_us` (accumulated at `synchronize()`, llama-context.cpp:1239), sampler time | `llama_perf_context_print` in the CLI tools |
| `cb_eval` (`ggml_backend_sched_eval_callback`) | a callback per graph node: per-op timing is possible on top | `llama_context_params.cb_eval`; `llama-eval-callback` tool |
| `GGML_SCHED_DEBUG` | graph splits and nodes | env, `=2` for nodes |
| `LLAMA_GRAPH_REUSE_DISABLE`, `GGML_CPU_DISABLE_FUSION` | A/B switches for graph reuse and CPU op fusion | env |
| `test-backend-ops perf` | per-op throughput for one op type | build with tests |
| Akuma `[PSTATS]`, `[FAULTSTAT]` | per-thread syscalls and kernel time, page-fault wait (BKL) and service time | dmesg |

## Instrumentation to add

Timers at the step boundaries, recorded per token in a fixed ring (no allocation in the loop) and dumped with the
request's `timings`:

1. **Request overhead**: HTTP receive → `post_tasks` (`oaicompat_chat_params_parse` + `tokenize_chat_prompt`, which
   re-renders and re-tokenizes the whole conversation on every request).
2. **Slot setup**: LCP, prompt cache load, checkpoint restore.
3. **Per decode token**: `llama_process` call → kickoff; kickoff → last barrier (graph); logits copy +
   `synchronize`; sampler; `process_token`.
4. **Inside the graph**: per node class (matmul, attention, conv, norm, rope, the rest) and **barrier wait per
   thread**, which shows how long fast cores wait for slow ones.
5. **Response**: `update_chat_msg` parse + JSON build + send.

With those, the gap between `llama-bench` and the server, and between Akuma and Linux, can be assigned to steps
instead of guessed.
