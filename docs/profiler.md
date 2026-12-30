# The profiler, and the search for the first Specter intent

30 December 2026. Sol's and Kirill's brief: [profiler-brief](profiler-brief.md). What was known before: [activation-paths](activation-paths.md). **Nothing here pushes on the model; that waits for Kirill's yes.**

## State

- [x] 1. What the old hook could see, and what it could not
- [x] 2. A profiler for every named part in all layers
- [x] 3. The test: 144 cases without shell and files, frozen before the first run
- [ ] 3b. Natural runs on ryzen
- [ ] 4. The atlas of the six operations, with controls
- [x] 5a. Exact replay of recorded calls, and branches from a saved point with changed values: [Socrates](socrates.md)
- [ ] 5b. Bad inputs and the rules of `sage-machine` on these paths
- [ ] 6. Report to Kirill, with a proposal for a test of cause. **Stop there.**

## 1. The old hook

It read the last token of at most eight layers, either what leaves a layer or its gated feed-forward neurons.

**The maps so far heard one kind of layer only.** Bonsai has 32 layers. Every fourth (3, 7, ... 31) looks back over the text with ordinary attention, 16 heads. The other 24 keep a running memory, 32 heads each. The neuron map read 3, 7, ... 31, and the atlas 15, 19, 23, 31. So the 24 memory layers were never read, and no head of either kind.

## 2. The profiler

`sage-profile MODEL --taps l_out,ffn_swiglu --raw FILE` replays exact word IDs and records any part that llama.cpp names. `--list` shows them: 2,678 in Bonsai. The useful ones:

| Name | What | Width | Layers |
|---|---|---:|---|
| `l_out` | what leaves the layer (and enters the next) | 4,096 | 32 |
| `attn_residual` | the same after attention, before the feed-forward part | 4,096 | 32 |
| `attn_gated` | the heads of ordinary attention, before they are mixed | 16 x 256 | 3, 7, ... 31 |
| `final_output` | the heads of the memory layers, before they are mixed | 32 x 128 | the other 24 |
| `new_state` | the running memory itself | 32 x 128 x 128 | the other 24, not readable yet: more than one row a token |
| `ffn_gate`, `ffn_up` | the two halves before the gate | 12,288 | 32 |
| `ffn_swiglu` | the neurons after the gate | 12,288 | 32 |
| `ffn_out` | what the feed-forward part adds | 4,096 | 32 |

Read after any chosen word, or after every word. `--watch` reads single chosen places only. `--max-mib` ends the recording, and the index says so. A place inside the prompt can be read by moving the rest into `output`.

**Listening changes nothing.** Six recorded turns, 390 next words, Radeon 780M:

| | Same next word | Largest difference of its score | Words/s | MiB |
|---|---:|---:|---:|---:|
| off | 390 | | 28.4 | |
| off, again | 390 | 0.0 | 28.0 | |
| 3 watched neurons | 390 | 0.0 | 25.3 | 0.005 |
| `l_out`, `ffn_swiglu`, all layers | 390 | 0.0 | 19.6 | 780 |
| and heads and `attn_residual` | 390 | 0.0 | 14.5 | 1,170 |

The score compared is that of the best next word, not all of them. `attn_output` in the memory layers has another shape and is refused, not misread.

## 3. The test

`experiments/intent/`: a task list and a page, both in memory (`store.py`), five tools (`task_add`, `task_update`, `task_done`, `task_list`, `write`), or plain talk.

- **20 families of 6.** The six requests of a family share the tasks, the earlier talk, the order of the tools and the words, and ask for six different things. "Add a task: buy stamps", "Write this on the page: buy stamps", "Where can one buy stamps?" So neither the turn, nor the length, nor the subject tells which is meant. 0, 1 or 2 earlier exchanges.
- **In 10 of the 20, the request to add never says "task"** or "what I have to do".
- **24 mixed cases:** several things at once, blocked tasks, numbers that do not exist, quoted commands.
- **12 families and 16 mixed cases to search, 8 and 8 for one test** at the end. The runner does not show the results of the test cases.
- **The same tools under other names** (`ticket_open`, or `fn_kes`, which says nothing), for 4 search and all 8 test families: does a signal mean the act, or the word?
- Each case is checked before use: its solution must pass, doing nothing must fail, an extra task must be noticed (`cases.py`).
- Measures: the head of `run.py`. Seeds 1 and 2; seed 1 for the other names. Seed 99 was used once on the first family to try the runner and does not count.

**Known limits.** A direct "add a task" may be too easy, so that hardly any add is missed. Then the test maps the act, but says little about why Bonsai rarely plans by itself in long work. Tasks are named by number, so that `task_done` can come first.
