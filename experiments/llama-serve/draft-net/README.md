# Can a tiny network guess better than the tables?

No: `docs/lfm3-gpu-840m.md`, "A small network beside the tables". Kept as the record of how that was measured on 27 December 2026; the paths are those of that
session. `corpus.py` tokenizes recorded turns through the server, `emb.py` takes the token vectors from the GGUF, `train.py FOLD 256 EPOCHS` trains on the other
tasks, `combo.py FOLD` scores tables, network and both. `adapt_c.cpp` wraps `common/ngram-adapt.h` for Python.

`tool-response.cpp` scores guesses by distance from the tool response, with a table for openings and extra weight for the latest message
(same document, "Tool responses").

`result-branches.py` (needs `prefix.py` beside it) and `empty.py` score guesses of whole tool results (same document, "Branching on a tool result").
