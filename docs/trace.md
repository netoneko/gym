# Do the layers know that a try will go wrong? Not better than counting looks (1 January 2027)

Plan, frozen before the recording: [plan-trace.md](plan-trace.md). The 400 tries of the [rewind study](back.md), read again on the yoga; five layers, right and wrong tries of the same place compared, one job held out at a time. 0.5 is chance. **Six or seven jobs: this describes, it proves nothing in general.**

| How often a right try scores above a wrong one of the same place | At the close of the last thought | At the begin of the last call |
|---|---:|---:|
| Number of looks before | **0.72** [0.57, 0.87] | **0.72** [0.57, 0.88] |
| The five cheap signs together | 0.71 | 0.72 |
| Best of the five layers | 0.69 (layer 20) | 0.66 (8, 14 and 26) |
| Best of five layers by luck, mean and highest of 20 | 0.56, 0.68 | 0.57, 0.67 |
| How unsure Bonsai was so far | 0.41 | 0.42 |

**By the rule fixed before, activations are not the next step:** no layer beats the cheap signs at either moment. Seen afterwards: among tries of a place with the **same** number of looks nothing is left, the layers give 0.32 to 0.36, below chance. So they carry that Bonsai has looked, not that it will be right. Being unsure does not foretell a mistake either.

## What does tell: did it look before it wrote?

Found afterwards (`looks.py`), with the tries of the [temperature study](warm.md) as a second set.

| Kind of failure | Looked first, right | Wrote at once, right |
|---|---:|---:|
| **Wrote over an input it had not read** (`chain-3`, `chain-7`), stock | **38 of 41** | **0 of 59** |
| the same, other temperatures | **49 of 57** | **0 of 38** |
| **Wrong command for the job** (the other five), stock | 9 of 59 | 52 of 215 |
| the same, other temperatures | 5 of 57 | 52 of 166 |

- **In the first kind the look is everything.** Bonsai makes up what the file holds; without reading it no command can be right, and with it nearly every one is. That is by the nature of the job, so it needs no statistics.
- **In the second kind it does not help.** In `chain-9` Bonsai looked in 75 tries, saw the right numbers, and wrote a wrong command in all of them. The jobs are mixed in these rows, so 9 of 59 against 52 of 215 does not say that looking harms.

**So there are two failures, and they need two repairs.** The first can be caught without a model: Sage sees that a command writes over an input no command has read, and holds it back (the input guard, already on the list). The second is not cured by going back, by temperature, or by looking.

Tables `evidence/trace/right-or-wrong.txt`, `looked-first.txt`. The recordings are 1.5 GB and stay on the machine.
