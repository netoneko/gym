# Lower-bit weights and a q8_0 KV cache on pop (Ryzen 7 8845HS, Linux), 2026-12-25

Quantized from the publisher's `LFM3-1.7B-BF16.gguf` (revision cd0c74c5, SHA256 39158a79...) with `llama-quantize
<type> 6` of fork commit 9d50d17f7, no importance matrix; QAD-Q4_0 is the publisher's (SHA256 43a7d09a...). None are
committed. `llama-bench -t 8 -r 2 -p 0 -n 64`, decode tok/s.

| weights | file | depth 0 | 8k |
|---|---|---|---|
| Q4_K_M (publisher) | 1.10 GB | 40.4 | 29.9 |
| Q4_K_S | 1.06 GB | 41.9 | 30.8 |
| QAD-Q4_0 (publisher) | 1.05 GB | 42.5 | 30.9 |
| IQ4_XS | 1.01 GB | 41.9 | 31.6 |
| Q3_K_M | 0.91 GB | 46.6 | 33.2 |
| Q3_K_S | 0.85 GB | 49.4 | 35.2 |
| Q2_K | 0.75 GB | 54.1 | 38.0 |

KV cache type, `-fa 1 -ctk T -ctv T -d 8192,16384`:

| weights | KV | 8k | 16k |
|---|---|---|---|
| Q4_K_M | f16 | 29.8 | 17.9 |
| Q4_K_M | q8_0 | 31.4 | 25.7 |
| Q3_K_M | f16 | 32.9 | 19.5 |
| Q3_K_M | q8_0 | 35.4 | 28.3 |
| Q2_K | f16 | 38.3 | 20.3 |
| Q2_K | q8_0 | 40.0 | 30.5 |

Quality of the lower-bit files is not measured here.
