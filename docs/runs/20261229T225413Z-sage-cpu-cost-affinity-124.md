# sage-cpu-cost-affinity

Started 2026-12-29T22:54:13Z on Linux 7.2.15-76070215-generic x86_64.

~~~
sage/check.py cost --model /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf --server target/sage-server/bin/llama-server --sage target/release/sage --raw runs/sage-cost-affinity-20261229T225413Z
2365b0e083745a09987fb7a6a304bfa55f180215
0b4e519bae69611818a85ff7f4a2e2ef45832c4e474ec56059998808c54d9bba  sage/check.py
CPU plugin default
bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517  /media/akuma/scratchpad/gym-sage/../models/Qwen3.5-0.8B-Q4_K_M.gguf
llama.cpp a5c906e234dd896beff7882dd406ca8f42b6b5a9; Cera unspecified
~~~

[Protocol and results](../sage-v0.md).

Exit 0 after 23 wall seconds. Output in `runs/20261229T225413Z-sage-cpu-cost-affinity-124`.

8 output rows.
bf30ba3c2465b41688c8140008eb1e42ebb658c2147451422db784ada383dc14  runs/20261229T225413Z-sage-cpu-cost-affinity-124/data.jsonl
