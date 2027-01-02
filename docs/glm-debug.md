# GLM debugs the failed short tasks

2 January 2027, yoga, 04:54 to about 06:18. [Plan](plan-glm-debug.md), frozen before. Evidence: `evidence/glm-debug`; every case with its rule: [cases.md](../evidence/glm-debug/cases.md).

**She finds the mistakes, and one sentence of hers turns most of them around. The mistakes are habits: left alone, the worker mostly makes the same one again.**

## Finding

36 recorded runs, not told which are wrong: **all 26 wrong ones found, 9 of 10 right ones left alone.** The tenth (Bonsai, fs4-20) has the right last output; she objected to a real slip, he also claims that a command had worked which had not. 12 minutes in all for 36 runs, 61 commands tried in copies of the machine.

In 20 of the 27 cases she put the mistake into the very first turn, in 4 into the second: it is made when the request is read, before anything ran.

## Repairing

The worker starts again before the turn she named, three seeds alone and the same three with her rule. Right when read, arm hidden:

| | Cases | Alone | With her rule |
|---|---:|---:|---:|
| LFM3 | 16 | 10 of 48 | **32 of 48** |
| Bonsai | 11 | 9 of 33 | **21 of 33** |
| **Both** | **27** | **19 of 81** | **53 of 81** |
| *old grade* | | *17* | *37* |
| Rules that would fit many tasks | 12 | 8 of 36 | 24 of 36 |
| Rules close to the method of this task | 15 | 11 of 45 | 29 of 45 |

Better in 19 cases, the same in 6, worse in 2. In 16 cases he was never right alone; with the rule 12 of these came right at least once.

- **The gain does not hang on the rules that give the method away.** The general ones do as well.
- **One theme runs through both models: how far a request reaches.** nl-6422, nl-5002, nl-8584, nl-9936 and nl-10355 are all "he looked in the top folder only". Five of the 18 tasks, and for four of them she wrote nearly the same rule.
- **Never right, with or without:** nl-1174 for LFM3 (he cannot turn "intermediate directories" into a path even when told; Bonsai can), fs4-24 and nl-11650 for LFM3 (he writes `/sysdep.c` for `/testbed/sysdep.c` six times out of six with the right line in front of him), nl-10395 for Bonsai.
- **Worse:** nl-7139 for Bonsai, 3 alone and 1 with a rule about building paths that made him write more code; fs1-58 for LFM3, 1 and 0.
- It costs time: a restart takes LFM3 22 s with the rule and 12 without, Bonsai 55 and 43.

## What weakens this

- **Each rule was written for the failure it was tested on.** That shows the worker can do the task and that her finding is right. It does not show that the rule is worth having. For that it has to help on tasks she never saw, and not hurt where he was right.
- The filter kept out names, numbers, paths and commands (49 refusals). It does not keep out a method in words: "replace only on word boundaries" says what to do.
- The split into general and method is mine and was made with the results known.
- Cases chosen because they failed, so some come right by chance: that is what the "alone" column is for.
- Any sentence at that place might help a little. There was no arm with a useless one.
- One reader. Right counts as in [nl3](nl3.md): what he told or did.

## My guess, before

She finds 21 to 24 of 26: too low, 26. Wrong about 1 of 10: right. Alone a quarter: right, 23 %. With the rule half for Bonsai and a third for LFM3: too low, 64 % and 67 %.

## What follows

Take the few rules that came up again and again, put them where every task sees them, and run them on tasks nobody has used for writing them, right ones included:
1. Files "in" or "under" a folder means the folders below it too, unless the request says otherwise.
2. If part of a request would have no effect the way you read it, you read it wrongly.
3. Say only what an output shows, and copy it exactly.
4. Before you finish, hold the output against each word of the request.

The last is close to the "check yourself" note that [did nothing](stabilization-completion.md) at the end of a run. Here the rule stands before the turn in which the mistake is made, and that may be the whole difference.

**Later, 2 January:** four general rules boiled down from hers were tried on 60 fresh tasks: 17 runs saved, 11 spoiled, [no clear gain](rules.md).
