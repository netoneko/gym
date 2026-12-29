# sage-cpu-cost-breakdown

Started 2026-12-29T22:46:49Z on Linux 7.2.15-76070215-generic x86_64.

~~~
sage/check.py cost --model /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf --server target/sage-server/bin/llama-server --sage target/release/sage --raw runs/sage-cost-breakdown-20261229T224649Z
2365b0e083745a09987fb7a6a304bfa55f180215
1dfb3cb8b00f77a3d02a845b1a7a4322a2cccdad030f04e29cdde38c359a959e  sage/check.py
CPU plugin default
bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517  /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf
llama.cpp a5c906e234dd896beff7882dd406ca8f42b6b5a9; Cera unspecified
~~~

[Protocol and results](../sage-v0.md).

Exit 0 after 21 wall seconds. Output in `runs/20261229T224649Z-sage-cpu-cost-breakdown-145`.

8 output rows.
2cfa084aed07fe0105b4d8abf3a8d40cb6c96db3b69957522e3d016408758beb  runs/20261229T224649Z-sage-cpu-cost-breakdown-145/data.jsonl
