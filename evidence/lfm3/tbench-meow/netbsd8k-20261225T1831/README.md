# NetBSD task, 8k slots, compaction at 6k, 3 runs per condition (2026-12-25)

Akuma llama-server on the yoga7 (fork 05b3348, `-c 16384 -np 2`: two 8k slots), LFM3-1.7B Q4_K_M, meow with the
system prompt, tool output capped at 5000 characters, 40 requests. Runs were stopped at 900 s, then at 600 s (the
cap was lowered mid-batch: `nb8k-cap.log`). Every final answer was read; all links given were valid where an answer
was given (`any` column).

| condition | right within 10 min | times of the right answers | compactions | wait per compaction |
|---|---|---|---|---|
| no compaction | 2/3 (+1 right at 608 s) | 111, 143, (608) s | 0 | - |
| summary at 6k (foreground) | 0/3 | - | 3-4 per run | ~11-12 s summary + re-prefill next turn |
| two-slot background at 6k | 2/3 | 87, 241 s | 0-3 per run | 13.5-14.6 s (summary 12.5-13.3 s + base prefill 1.8-2.7 s) |

With 3 runs a cell, 0/3 against 2/3 is within chance (p of 0/3 at a 60 % success rate is ~6 %); every failure is the
same wander through the mirror tree. The tools here finish in under a second, so the background compaction's whole
cost shows as the client's wait.
