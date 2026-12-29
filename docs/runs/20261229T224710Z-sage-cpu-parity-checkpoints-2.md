# sage-cpu-parity-checkpoints

Started 2026-12-29T22:47:10Z on Linux 7.2.15-76070215-generic x86_64.

~~~
sage/check.py parity --model /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf --server target/sage-server/bin/llama-server --sage target/release/sage --raw runs/sage-parity-checkpoints-20261229T224710Z --checkpoints 32
2365b0e083745a09987fb7a6a304bfa55f180215
1dfb3cb8b00f77a3d02a845b1a7a4322a2cccdad030f04e29cdde38c359a959e  sage/check.py
CPU plugin default
bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517  /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf
llama.cpp a5c906e234dd896beff7882dd406ca8f42b6b5a9; Cera unspecified
~~~

[Protocol and results](../sage-v0.md).

Exit 1 after 44 wall seconds. Output in `runs/20261229T224710Z-sage-cpu-parity-checkpoints-2`.

8 output rows.
5c027f61f8198287ad911dbcdd910f5ec65989f2ad93ee7ce1ce61621f437cbf  runs/20261229T224710Z-sage-cpu-parity-checkpoints-2/data.jsonl
