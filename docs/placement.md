# Where the four rules go: preliminary

2 January 2027, yoga, evening. [Plan](plan-placement.md), frozen before. **Not finished:** Bonsai has 40 of his 60 tasks, LFM3 36 of 60 (his second block was still running; only tasks with all four arms done are in). Old automatic grade only, nothing read by hand yet. `evidence/placement`.

| Bonsai, 40 tasks | Right | Saved | Spoiled | Exact p | Seconds |
|---|---:|---:|---:|---:|---:|
| A, no rules | 27 | | | | 1793 |
| B, in the system prompt | 28 | 4 | 3 | 1.00 | 2261 |
| C, behind the request | 28 | 7 | 6 | 1.00 | 2065 |
| D, behind the request, only those GLM picks | 28 | 8 | 7 | 1.00 | 1680 |

| LFM3, 36 tasks | Right | Saved | Spoiled | Exact p | Seconds |
|---|---:|---:|---:|---:|---:|
| A, no rules | 17 | | | | 766 |
| B, in the system prompt | 16 | 2 | 3 | 1.00 | 655 |
| C, behind the request | 14 | 4 | 7 | 0.55 | 988 |
| D, behind the request, only those GLM picks | 19 | 7 | 5 | 0.77 | 835 |

Saved and spoiled are against A. D's seconds leave out GLM's picking, about 3 s a task.

**So far the place makes no difference that shows.** Over both models A has 44 of 76, B 44, C 42, D 47. Rules behind the request change more answers than rules in the system prompt (24 against 12 for C and B), but about as many for the worse as for the better. There is no arm with the same length of text and no rules in it, so part of that may be any extra text at all.

**Do not read the blocks alone.** Bonsai's C and D were two behind A in the first block and three ahead in the second. LFM3's D was one behind, then three ahead. That is how far 20 tasks swing.

My guess was C three to five ahead of A over both models. It is two behind.

Still to come: the rest of LFM3's second block, the third block of both, then the reading by hand with model and arm hidden. The automatic grade has been wrong before, in both directions.
