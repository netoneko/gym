# ministral-decision-causal

Started 2026-12-29T16:56:27Z on Linux 7.2.15-76070215-generic x86_64.

~~~
/usr/bin/python3 experiments/tool-activations/causal.py target/debug/gym /tmp/claude-1001/s/557341086524/scratchpad/wt-gym-lfm3/runs/models/Ministral-3-3B-Instruct-2512-Q4_K_M.gguf runs/tool-decision-HkTD5WHE/capture.jsonl runs/tool-causal-UmLXZBL7/deltas.f32
135c1b3c1277253b7387da7ab4ddc9591adc30f0
e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f  /usr/bin/python3
CPU plugin default
9ed150d4367e68df0ac8e1540f6ddc65b42d0ee26378329d1ecbca60f93fc5f8  /tmp/claude-1001/s/557341086524/scratchpad/wt-gym-lfm3/runs/models/Ministral-3-3B-Instruct-2512-Q4_K_M.gguf
llama.cpp 7c3a2127f64eb579177cd73ac1a3d83f01a1d545; Cera unspecified
~~~

[Protocol and results](../ministral-tool-activations.md).

Exit 0 after 153 wall seconds. Output in `runs/20261229T165627Z-ministral-decision-causal-396`.

5 output rows.
2269580d0d2c5e969443956462bebcdd0ac830bc4bcb5e322ff97d802eb455d6  runs/20261229T165627Z-ministral-decision-causal-396/data.jsonl

Gym SHA256 `bab677459dfc4b54e1b2d2d1a35bf132c5506e8cd83067e0166da46828c9ed83`. CPU-only stock AVX2 on AMD Ryzen 7 8845HS, four threads at nice 19, context and batch size 512, flash attention off. A fresh process checked memory and loaded the model for each prompt. It reset model memory between the 11 trials for that prompt. The minimum available memory before any process was 9,981 MiB, and the three processes totaled 147.3 wall seconds. There was no grading or tool execution.

The three prompts are the same reconstructions used in the decision capture. Direction fitting used only the original 31 training tasks. All three zero-delta gaps matched the originals exactly. The fitted direction did not consistently beat the signed equal-norm random controls. The raw logits, directions, training task IDs, and checks are under `runs/tool-causal-UmLXZBL7`. The linked report gives the signed changes for every prompt.
