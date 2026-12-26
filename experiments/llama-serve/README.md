# llama-serve: the yoga7 llama-server and its benchmark scripts

Moved from the untracked `bench/` in the llama.cpp checkout on the yoga (2026-12-26); their raw
output from 2026-12-25 is in `evidence/lfm3/llama-bench-20261225/`.

- `serve-q.sh QUANT` — the production server (port 8080). No-OpenMP build, decode `-t 6` one per
  physical core, prefill `-tb 11`. Start it on Akuma with
  `nohup sh /src/github.com/netoneko/gym-lfm3/experiments/llama-serve/serve-q.sh Q4_K_M > /root/llama-server.log 2>&1 &`.
- `serve-q-openmp.sh` — what it replaced (OpenMP build, `-t 8 -tb 12`).
- `serve.sh`, `serve-stats.sh` — earlier one-slot servers; `run-bench.sh`, `run-depth.sh`,
  `prefill.sh` — llama-bench sweeps (run from the llama.cpp checkout; they write `bench/`).

Same 1424-token prompt, 256 tokens, yoga7 on Akuma, 2026-12-26:

| | prefill tok/s | decode tok/s |
|---|---|---|
| `serve-q-openmp.sh` | 199 | 41.3 |
| `serve-q.sh` | 262 | 44.4 |

Why: `docs/runs/20261226T030000Z-lfm3-barrier-cost-akuma-vs-linux.md`.
