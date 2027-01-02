# Plan: the same four rules, in another place

2 January 2027, yoga's GPU, after [the semantic interventions](plan-semantic-intervention.md), whose brief it belongs to. Written while those ran; of their results nothing had been read. Code: `experiments/placement`.

**Question.** Four general rules in the prompt [did not clearly help](rules.md). One sentence of GLM's behind the request did. Is it the place, or that hers was about the case in hand?

| Arm | |
|---|---|
| A | No rules. |
| B | The four rules as four more lines in the prompt's list of how to work, exactly as before. |
| C | The same text behind the request, in the same message: "Note from the runtime:" and the four lines. Not in the prompt. |
| D | As C, but only the rules GLM picks by number, or none. |

GLM sees the request alone, picks once, and the pick counts for both models. She writes nothing that he reads. Without a usable answer in 30 s: none. Where she picks none, D is A; where all four, D is C; those are not run again.

**B against C** is the place. It is also another speaker: the prompt is the system's message, the note stands in the user's. **C against D** is the choice. It is also a shorter text. A note that says nothing is not among the arms.

**Tasks** (`battery`): 60 fresh ones, the next in the shuffle, positions 660 to 972, by the same rule as before. Each passes with its solution and fails untouched. The rules are older than any look at them (04794d1). `families.tsv` was written before the runs. Where the request leaves the depth open, both readings are right.

**Runs.** LFM3 1.7B and Bonsai 9B, seed 1, 300 s, all else as in experiment 1. The four arms of a task follow each other; who begins turns from task to task. Up to 480 runs. No grade is printed while it runs.

**Counted** as in experiment 1: right when read by hand with model and arm hidden, the old grade beside it, saved and spoiled with an exact sign test, seconds and tokens, her picks by family.

**My guess (Claude):** B as before, one or two more than A. C three to five more than A over both models, since the last words weigh more. D about the same as C: what is left out was harmless. She picks rule 1 in half of the tasks and rule 4 nearly always.
