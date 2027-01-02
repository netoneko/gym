# Where the four rules go: preliminary

2 January 2027, yoga, evening. [Plan](plan-placement.md), frozen before. **Not finished:** two of three blocks are in, 40 of 60 tasks for each model. Old automatic grade only, nothing read by hand yet. `evidence/placement`.

| Bonsai, 40 tasks | Right | Saved | Spoiled | Exact p | Seconds |
|---|---:|---:|---:|---:|---:|
| A, no rules | 27 | | | | 1793 |
| B, in the system prompt | 28 | 4 | 3 | 1.00 | 2261 |
| C, behind the request | 28 | 7 | 6 | 1.00 | 2065 |
| D, behind the request, only those GLM picks | 28 | 8 | 7 | 1.00 | 1680 |

| LFM3, 40 tasks | Right | Saved | Spoiled | Exact p | Seconds |
|---|---:|---:|---:|---:|---:|
| A, no rules | 18 | | | | 1120 |
| B, in the system prompt | 17 | 2 | 3 | 1.00 | 841 |
| C, behind the request | 17 | 6 | 7 | 1.00 | 1142 |
| D, behind the request, only those GLM picks | 21 | 8 | 5 | 0.58 | 1046 |

Saved and spoiled are against A. D's seconds leave out GLM's picking, about 3 s a task.

**So far the place makes no difference that shows.** Over both models A has 45 of 80, B 45, C 45, D 49. D's lead is 16 saved against 12 spoiled (p 0.57), and all of it comes from the second block: there D is 7 ahead over both models, in the first it is 3 behind. Rules behind the request change more answers than rules in the system prompt (26 against 12 for C and B), but C and B each as many for the worse as for the better. There is no arm with the same length of text and no rules in it, so part of that may be any extra text at all.

**Do not read the blocks alone.** Bonsai's C and D were two behind A in the first block and three ahead in the second. LFM3's D was one behind, then four ahead. That is how far 20 tasks swing.

My guess was C three to five ahead of A over both models. It is level.

Still to come: the third block of both, then the reading by hand with model and arm hidden. The automatic grade has been wrong before, in both directions.
