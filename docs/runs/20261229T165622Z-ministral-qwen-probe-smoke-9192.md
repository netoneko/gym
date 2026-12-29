# ministral-qwen-probe-smoke

Started 2026-12-29T16:56:22Z on Linux 7.2.15-76070215-generic x86_64.

~~~
target/debug/gym probe /tmp/claude-1001/s/557341086524/scratchpad/llm/src/github.com/netoneko/gym/q.gguf List\ active\ boxes.
135c1b3c1277253b7387da7ab4ddc9591adc30f0
82d882325964d41c3ad1a121405db2041b9731c9f5796fd02083886a4138b614  target/debug/gym
CPU plugin default
bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517  /tmp/claude-1001/s/557341086524/scratchpad/llm/src/github.com/netoneko/gym/q.gguf
llama.cpp 7c3a2127f64eb579177cd73ac1a3d83f01a1d545; Cera unspecified
~~~

[Protocol and results](../ministral-tool-activations.md).

Exit 0 after 1 wall seconds. Output in `runs/20261229T165622Z-ministral-qwen-probe-smoke-9192`.

72 output rows.
f41695f96345b58db684fe2a7b14a8bed2b70a22f9ad234dc1c629b5510f86ea  runs/20261229T165622Z-ministral-qwen-probe-smoke-9192/data.jsonl

This is the ordinary probe smoke check from `docs/experiment.md`, using the same portable CPU-only stock llama.cpp build as the activation captures. The CPU was an AMD Ryzen 7 8845HS. The probe used four threads at nice 19, with 9,757 MiB available before launch. It returned 72 rows for the documented prompt, matching the expected count. Decode checking passed. This is a regression check on the probe entry point and involved no grader or command execution.
