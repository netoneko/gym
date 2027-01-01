# Gym-adapted LOCA-bench: does more context help within ten minutes?

Plan, written before any pilot run. The brief is [briefs/gym-locabench-context-experiment.md](briefs/gym-locabench-context-experiment.md). These are **not** official LOCA-bench scores: tasks, tools and judge are LOCA-bench's, the model runs in Socrates and in our own loop.

## What is compared

| Arm | Context | Task load |
|---|---:|---|
| A | 16,384 | 8K |
| B | 24,576 | 8K |
| C | 16,384 | 16K |
| D | 24,576 | 16K |

B − A is the main question, D − C the second. The numbers are the exact context that the backend is opened with; input and output share it.

## The same in every arm

- **Model and machine:** Ternary-Bonsai-2-9B Q2_0, stock weights, on the yoga's GPU under Akuma. Temperature 0.7, top_p 0.8, the same seed for both arms of a pair.
- **Ten minutes:** the clock covers reading the first prompt, writing, tools, retries. Loading the model and building the task are outside it and are recorded.
- **50 turns.** One turn is one answer of the model with its tool calls.
- **Length of a turn:** 4,096 words, of these 1,024 of thought, after which the thought is closed. A run that reaches the 4,096 ends as "too long" and is listed by name.
- **Raw history.** Nothing is shortened, summarised, trimmed or repaired. What does not fit ends the run.
- **What the model is told:** LOCA-bench's own request, then the same three sentences on calls, minutes and `claim_done`; after each call, what is left of both. The size of the context is told in neither arm.

## Right or wrong

Upstream's judge decides, when the model claims to be done or answers without a call, within the ten minutes. A run that was cut off is wrong; the judge is asked about what it left behind only for the record.

## What had to be adapted

- LOCA-bench is pinned at `8b6fac49d9edd92922593e703b74ea255357c3ec`; its dependencies are those of 30 April 2026.
- Everything that the model starts runs in a sandbox without a network. `npx`, `uvx` and `uv` are stand-ins that start the installed packages.
- Upstream continues quietly if a tool server does not start. Here that is an error.
- Upstream builds the time of day into a task. Each task is therefore built once, and every run starts from those exact bytes.
- An argument that may be of several types is turned into the type that its schema allows.

## Before the pilot

- Each pilot task comes out of its saved state twice without one different byte; its judge refuses it untouched; its judge accepts the right solution, done with the same tools (`check.py`, `fixture.py`).
- One smoke run per context on ABTesting state 4. They are not results. Both used up their 50 turns (330 s and 407 s) without finding a table, repeating one query 34 times; no malformed call, no overflow.

## Known before any result

The descriptions of the tools take most of the room. At 8K load the first prompt is 5,481 to 19,217 tokens. **CanvasArrangeExam and WoocommerceNewWelcome do not fit into 16K at all, and WoocommerceStockAlert has 499 tokens left.** Any gain of 24K in those three would only say that they can be started.

## Pilot: 12 runs

Three families, state 0, seed 1, both loads, both contexts:

| Family | Kind of work | First prompt |
|---|---|---:|
| ABTesting | database queries, a table, one action | 6,361 |
| SetConfCrDdl | reading mail, calendar entries | 6,484 |
| CanvasListTest | course site with pages of results, two tables | 11,774 |

Chosen for different tools and because all three can start at 16K; no model had been run on them. The arm that goes first alternates. States 1 to 3 stay unopened for the larger run.

The pilot is to show whether the apparatus works, what ends the runs, and whether 24K is used at all. With three families it cannot show an effect. The list, seeds and rules of the larger run are fixed after it and before its first run.
