# sage-cpu-parity-matched-split

Started 2026-12-29T22:50:57Z on Linux 7.2.15-76070215-generic x86_64.

~~~
sage/check.py parity --model /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf --server target/sage-server/bin/llama-server --sage target/release/sage --checkpoints 32 --match-checkpoint-split --raw runs/sage-matched-20261229T225057Z
2365b0e083745a09987fb7a6a304bfa55f180215
daf0678b02130e1bff9841df228a17cfe17cdbc967ac1e872b655f0ed2999ade  sage/check.py
CPU plugin default
bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517  /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf
llama.cpp a5c906e234dd896beff7882dd406ca8f42b6b5a9; Cera unspecified
~~~

[Protocol and results](../sage-v0.md).

Exit 0 after 48 wall seconds. Output in `runs/20261229T225057Z-sage-cpu-parity-matched-split-248`.

8 output rows.
0c807b8b59bb7a1383b7540ec4853bfa7e3fa1012900d5e46cd5c75f3292f920  runs/20261229T225057Z-sage-cpu-parity-matched-split-248/data.jsonl
