# Meow or Mistral Vibe: is it the model or the harness?

Plan of the pilot, written before its first run. Brief: [briefs/gym-vibe-harness-experiment.md](briefs/gym-vibe-harness-experiment.md).

| Arm | Model | Harness |
|---|---|---|
| A | Ministral 3 3B Instruct 2512, Q4_K_M | Meow |
| B | the same | Vibe 3.2.10 |
| C | Ternary-Bonsai-2-9B, Q2_0 | Meow |
| D | the same | Vibe 3.2.10 |

## Setup

- **Model on the yoga** (GPU, Akuma, llama-server), **harness on the workstation** under Linux, for all four arms. Context 16,384, one slot.
- **One box for both harnesses:** Alpine 3.25 with Python 3.14, Vibe from PyPI with the hashes of its own lock file (`vibe-freeze.txt`, source `62b3b081`). A fresh folder for each run, no network. The only way out is a socket to `proxy.py`.
- **The proxy** sets the same sampler, seed and thinking limit in every request of both harnesses and keeps every request and answer. Bonsai: temperature 0.7, top_p 0.8, top_k 20, min_p 0, at most 256 words of thought, as in the errands. Ministral: temperature 0.1, as its makers advise.
- **Limits:** 600 seconds and 50 requests. Before each run the server is given another prompt, so that each run reads its own beginning.
- **Meow** is the plain loop of the errands collection: bash, python, write_text, tasks; no catching, no asking, no syntax help. Two things differ from there: its prompt does not claim a network, and it compacts at 12,288 tokens in place of 9,000, as the context is larger.
- **Vibe** is as it comes, with its own prompt, tools and compaction. Telemetry, updates, connectors, MCP and the two web tools are off. Its sub-agents stay on.

## Tasks and grading

The six local errands, word for word: preferences, inventory, elapsed, meeting, dispatch, reservations. One seed, 24 runs. They have been used in development, so **the pilot names no winner.**

`grade.py` takes the frozen checker for the artifact and decides by rule what was left to a reader before: the repaired script is run on other input, twelve calls of `elapsed.py`, the total told in the last answer, the given files unchanged. What stands when time runs out is graded the same in both. It does not check whether he tried three examples in `elapsed`, and so can be kinder than the old grades.

## Seen in the preflight

- Each model reads a file and changes a line in each harness, with valid calls. Three of four edits were right.
- **The first prompt is about 7,800 tokens in Vibe and 680 in Meow** (Bonsai; Ministral 7,380 and 470). Half of the context is gone before the work begins, and reading it takes Bonsai 45 seconds.
- **The one wrong edit:** Ministral in Meow wrote the file anew without having read it, with made-up fruit. In Vibe it guessed too; the edit tool refused, since the text was not there, and it then read the file and did it right.
- Ministral needs half-size working buffers (`-ub 256`) to fit the GPU memory; the same in both of its arms.

## Afterwards

Only then the list of 12 fresh tasks with two seeds is fixed, and the separate parts of Vibe (prompt, tool definitions, file tools, error texts) are tried on Meow.

## Change, 1 January, after 8 of the 24 runs: a trimmed Vibe

Those eight, Ministral on the yoga, four in each harness, are kept and told apart; one more was stopped half way. They showed that stock Vibe spends nearly half the context on its first prompt, and that its compaction cannot work with Ministral on this server. What follows is the arm **`vibe-trim`**, and it is not stock Vibe:

- **Five tools stay:** `read_file`, `write_file`, `edit`, `bash`, `todo`. Gone are `run_typescript`, `search_tool_functions`, `wait` and the scratchpad, with what the prompt said of them, and sub-agents and background processes, which need them.
- **Shorter tool descriptions** (`trim.json`). Every parameter keeps its description, but for one sentence that named a function which is gone. The working rules in the prompt stay word for word.
- **Compaction at 12,288 tokens,** as in Meow. The proxy makes the turns alternate as Mistral's template demands.
- First prompt with Ministral: 3,250 tokens in place of 7,400.
- **Everything on ryzen now,** both models, one after the other, so that times can be compared. Weights, sampler, limits, tasks and grader are the same as before.

First the six tasks with each model in `vibe-trim`, seed 1. Before each six, a job that forces a compaction has to get through it; it is not counted. Still no winner is named from one seed.
