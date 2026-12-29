# sage-cpu-logit-difference

Started 2026-12-29T22:50:05Z on Linux 7.2.15-76070215-generic x86_64.

~~~
sage/check.py diagnose --model /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf --server target/sage-server/bin/llama-server --sage target/release/sage --checkpoints 32 --differences runs/20261229T224710Z-sage-cpu-parity-checkpoints-2/data.jsonl --tracer target/sage-trace-logits.so --raw runs/sage-diagnose-20261229T225005Z
2365b0e083745a09987fb7a6a304bfa55f180215
9e58a96f6970623fc560241cbba2f548d166909db47061237b991406fb9e66de  sage/check.py
CPU plugin default
bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517  /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf
llama.cpp a5c906e234dd896beff7882dd406ca8f42b6b5a9; Cera unspecified
~~~

[Protocol and results](../sage-v0.md).

Exit 0 after 52 wall seconds. Output in `runs/20261229T225005Z-sage-cpu-logit-difference-104`.

6 output rows.
318a8c4702392c8217ed3241e5fbed71bab96dfb46a95a09fd1b2fe12a91d4b7  runs/20261229T225005Z-sage-cpu-logit-difference-104/data.jsonl
