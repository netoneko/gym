# ministral-decision

Started 2026-12-29T16:24:48Z on Linux 7.2.15-76070215-generic x86_64.

~~~
/usr/bin/python3 experiments/tool-activations/capture.py target/debug/gym /tmp/claude-1001/s/557341086524/scratchpad/wt-gym-lfm3/runs/models/Ministral-3-3B-Instruct-2512-Q4_K_M.gguf runs/ministral-frozen decision
135c1b3c1277253b7387da7ab4ddc9591adc30f0
e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f  /usr/bin/python3
CPU plugin default
9ed150d4367e68df0ac8e1540f6ddc65b42d0ee26378329d1ecbca60f93fc5f8  /tmp/claude-1001/s/557341086524/scratchpad/wt-gym-lfm3/runs/models/Ministral-3-3B-Instruct-2512-Q4_K_M.gguf
llama.cpp 7c3a2127f64eb579177cd73ac1a3d83f01a1d545; Cera unspecified
~~~

[Protocol and results](../ministral-tool-activations.md).

Exit 0 after 654 wall seconds. Output in `runs/20261229T162448Z-ministral-decision-508`.

48 output rows.
3ded77e924de0597dede09fc4ac7655014eb900efd5c294addb19937ff8c137d  runs/20261229T162448Z-ministral-decision-508/data.jsonl

The stock CPU build used portable AVX2, without OpenMP or a GPU backend, on an AMD Ryzen 7 8845HS. The capture used Gym SHA256 `82d882325964d41c3ad1a121405db2041b9731c9f5796fd02083886a4138b614`, two threads, nice 19, flash attention off, and a context and batch of 512. The frozen manifest SHA256 is `3c68727596451a94b30ecc39b1e4b74c357458b2cbe7fadf6bff31d1837501f0`. Capture records the reconstructed prompts and request digests. No grading or tool execution occurred.

Capture completed all 46 tasks. Another three independent forwards checked repeatability. The 49 process calls totaled 644.8 wall seconds, with a minimum of 7,664 MiB available at launch. The outer wrapper was edited during this run and Bash failed parsing its continuation after the successful recorder exit. I compared its output copy byte for byte with the complete raw record and ran verification and analysis separately on that capture. Results are in `runs/tool-decision-HkTD5WHE`. The wrapper passed `bash -n` before the next mode. Only one copy of the raw bytes is kept on disk.

The planned layer had balanced accuracy 0.903 versus 0.885 from prompt length. The best site reached 0.916 and had a conditional scan-adjusted p-value of 0.00501. The contrast passes the coarse permutation control with a small advantage over length. See the linked report for intervals and the separate planned-layer result.
