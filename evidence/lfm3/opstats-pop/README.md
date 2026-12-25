# Per-op decode time on pop (Ryzen 7 8845HS, Linux), 2026-12-25

llama.cpp fork `akuma` at 9d50d17f7 (`GGML_CPU_OP_STATS=2`: single-token graphs only), LFM3-1.7B Q4_K_M,
`llama-bench -t 8 -r 3 -p 0 -n 64 -d D`. The `pp512.txt`, `tg0.txt`, `tg4k.txt` files are from `=1` (all graphs; the
`-d` prefill batches are mixed into `tg4k.txt`, so read `tg-d4096.txt` instead). `tg-t*.txt`: thread sweep at depth 0.
The repeated tables in `tg-t*.txt` are one table printed once per thread (a race in the first version, fixed).

| depth | tok/s | q4_K matmul ms | q6_K matmul ms | flash attn ms | everything else ms |
|---|---|---|---|---|---|
| 0 | 40.0 | 15.9 (44.9 GB/s) | 8.0 (47.0 GB/s) | 0.1 | 0.7 |
| 4096 | 33.3 | 15.9 (45.1 GB/s) | 7.6 (49.2 GB/s) | 4.0 | 0.7 |
| 8192 | 29.9 | 16.2 (44.1 GB/s) | 8.0 (46.9 GB/s) | 8.1 | 0.7 |

Threads at depth 0: matmul bandwidth is 43.7 GB/s at 2 threads, 44.6 at 8, 49-54 at 16 (SMT).
