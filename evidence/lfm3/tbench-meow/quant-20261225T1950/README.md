# Weight quantization on the 16 tbench tasks, Akuma CPU (yoga7), 2026-12-25

llama-server fork 05b3348 on Akuma 42cefd9e: `-t 8 -tb 12 -c 32768 -np 2 -fa on -ctk q8_0 --jinja`; meow with the
system prompt, two-slot background compaction at 12k (never fired: the largest context was ~6k), tool output capped
at 5000 characters, 20 requests per task. Quantized files: see `../../opstats-pop/quant-kv.md`.

| weights | pass 1 | pass 2 | wall per pass |
|---|---|---|---|
| Q4_K_M | 14/16 | 15/16 | 4.6, 6.2 min |
| Q3_K_M | 16/16 | 14/16 | 6.9, 6.6 min |
| Q2_K | 0/4 (stopped) | - | 7.9 min for 4 tasks |

Q2_K was stopped after 4 tasks: it thinks at length (6,118 tokens on ic-14), answers without running a command,
and writes code that calls methods that do not exist. Q3_K_M is not distinguishable from Q4_K_M on these short
tasks; it generated more tokens per pass (15.7-17.1k against 10.6-14.5k), which ate its decode-speed advantage.
