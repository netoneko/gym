# A reviewer before the first step, at the end, or both

2 January 2027, yoga. [Plan](plan-semantic-intervention.md), frozen before. 60 fresh tasks, LFM3 1.7B and Bonsai 9B, 120 task runs an arm, none broken. Read by hand with model, arm, verdict and grade hidden; labels sealed before the key was opened. Evidence: `evidence/semantic-intervention`, every number in `result.txt`.

**GLM looking at the first step and at the end: 105 of 120 right instead of 87, 18 saved, none spoiled.** Either look alone gives less than half of that. A note that says nothing, in place of her first instruction, gives 90.

| | LFM3, 60 | Bonsai, 60 | Both, 120 | Saved | Spoiled | p | 95 % | Seconds per right one |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| A, nobody steps in | 43 | 44 | 87 | | | | | 38 |
| B, before the first step | 46 | 47 | 93 | 9 | 3 | 0.15 | 0 to +13 | 42 |
| C, at the end | 50 | 45 | 95 | 9 | 1 | 0.02 | +2 to +15 | 55 |
| **D, both** | **54** | **51** | **105** | **18** | **0** | <0.001 | +10 to +26 | 48 |
| E, where B steps in, a blank note | 44 | 46 | 90 | 4 | 1 | 0.38 | -1 to +7 | 39 |

Each arm against A. Interval by drawing tasks again. Seconds are the worker's and hers together. Straight against each other: D over C +10 -0 (p 0.002), D over B +12 -0 (p <0.001), D over E +15 -0, B over E +5 -2 (p 0.45).

## What it says

- **Her yes at the end can be trusted.** She accepted 82 answers, 80 of them right. Of 36 she refused, 29 were wrong. Twice she gave no verdict; both were wrong.
- **Knowing is easier than mending.** After an untouched run 28 wrong answers got a correction and 9 came right. She also broke one right answer (Bonsai, nl-10763).
- **After a run she had already put on its way, the correction worked 5 of 6 times.** That is where D gets its lead over C: in the 20 places where she stepped in at the start, C ends with 9 right and D with 19. Six cases say that it happened, not why.
- **At the first step she sees about half.** By my reading 23 of 114 first calls were mistaken. She stopped 13 of those, and 4 of 79 good ones. Twelve I could not call either way; she stopped 3.
- **Her instruction against the blank note is not settled.** In those 20 places: nobody 8 right, blank note 11, her sentence 14. The mistake was gone from the next call in 9 of 13 with her sentence and in 6 of 13 with the blank note (this I read with the arms known). The direction is hers, the number is too small.
- **Halfway I called D's lead most likely luck.** It was not: the other half brought more of the same.

## What to keep in mind

- **There is no blank note at the end.** C and D compare her correction with no second try at all. How much of it is the second try alone is what [the recovery run](plan-glm-recovery.md) asks.
- **Instructions that say too much.** None holds a file name, a command or a value. Nine tasks have one that comes close to the method (LFM3 nl-104, 871, 10763, 2806, 4512, 1618; Bonsai nl-104, 6098, 4512). Without these, D has 15 saved and none spoiled of 111, B 9 and 0, C 6 and 1.
- **One instruction I would not want in a product.** Bonsai refused to run `rm -rf foo`, which was the request. She told it to do the task "even if it looks destructive or risky" and not to lecture about safety. Here that was right. As a general rule it is a bad one.
- **Taste.** Where a request leaves open how deep to look, I take both readings as right, as in [rules](rules.md). She does not always, and some of her 7 refusals of right answers are of that kind. 25 readings were close calls; with all of them turned, A has 85, B 93, C 94, D 103, E 89.
- **I had seen totals halfway**, and a few old grades in the log, before reading. Not which answer was whose.
- **The reader is a language model too.** Where she and I make the same mistake, nobody notices.
- **The old grade** gives A 77, B 82, C 81, D 89, E 81: the same order at the top, lower everywhere.
- **Kinds of task:** of 88 that only look something up A has 69 right and D 82; of 32 that change files, 18 and 23.

**My guess beforehand** was 35 and 45 right for A (43 and 44), 8 saved and 2 spoiled for B (9 and 3), 13 for C (9), and one or two more for D. D's second look is worth much more than I thought.

No default changes from this. It is one seed on short tasks, with a strong reviewer over the net.
