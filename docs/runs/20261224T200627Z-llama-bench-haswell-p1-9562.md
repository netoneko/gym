# llama-bench-haswell-p1

Started 2026-12-24T20:06:27Z on Akuma 6.6.6-akuma-0.0.10 x86_64.

~~~
/tmp/claude-0/-src-github-com-netoneko-gym/a41e0ad7-c423-438f-a37b-e7d0d035d3ed/scratchpad/bench/haswell/llama-bench -m q.gguf -t 1\,4\,8\,12 -o jsonl
4189400d40a58fd03d7becba86ace24e5f6e1634
46b95414fbf9cf4e4d281f4e5258c25250e53ecc72288aeb5b7676d2484671f2  /tmp/claude-0/-src-github-com-netoneko-gym/a41e0ad7-c423-438f-a37b-e7d0d035d3ed/scratchpad/bench/haswell/llama-bench
CPU plugin haswell (stock llama-bench 1.1.1, plugin dir /tmp/claude-0/-src-github-com-netoneko-gym/a41e0ad7-c423-438f-a37b-e7d0d035d3ed/scratchpad/bench/haswell)
~~~


Exit 0 after 179 wall seconds. Output in `runs/20261224T200627Z-llama-bench-haswell-p1-9562`.

8 output rows.
6229ed73e3f1bba2d436e9906cf303698d6f2bb71b8bef8d489ee65b9168a995  runs/20261224T200627Z-llama-bench-haswell-p1-9562/data.jsonl

Stock llama-bench 1.1.1 (commit 731c0117) through a scratchpad wrapper; see docs/akuma.md, Stock llama-bench, 2026-12-24.
Background sweep: its 12-thread cells collapsed (decode about 8 tokens/s) under competing load and are replaced by the t12fg foreground reruns.
