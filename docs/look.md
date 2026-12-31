# Does it help to say first what should come out?

31 December 2026. 168 runs, stock Ternary-Bonsai-2-9B on one machine, by [the plan](plan-look.md) frozen before the first of them. Numbers: `evidence/look/main.txt`; the runs: `evidence/look/runs.jsonl.xz`.

**No. One sentence in the system text changes nothing measurable**, whichever sentence it is.

| 14 jobs, 42 runs an arm | Parts right | Whole jobs right | Turns | Seconds |
|---|---:|---:|---:|---:|
| `plain`: no sentence | 77.2% | 25 | 25 | 144 |
| `care`: work carefully | 75.6% | 24 | 32 | 176 |
| `look`: print and compare after each step | 77.2% | 24 | 31 | 167 |
| `expect`: write down the expected lines first | 74.8% | 25 | 29 | 175 |

- **The test:** `expect` minus `care` -0.8 points [-16.7, +13.4], p = 0.94. The interval is wide: an effect of up to 13 points either way is not ruled out. No other pair differs either.
- The three sentences cost about 20% more time than `plain`.
- The mixed jobs came out nearly all right in every arm (97.6 to 100%). All that is to be learned is in the chains.

After the first seed `expect` led `care` by 6.6 points, and in the pilot it was perfect. Both leads are gone, as in [lists.md](lists.md).

## What goes wrong

**All below was looked for after the runs.** It tests nothing; it says what to test. `experiments/look/why.py`, `evidence/look/why.txt`. 132 chain runs: 66 came out whole, 66 did not.

- **Two kinds of step are the first mistake in 49 of the 66.** "Every line twice, one directly below the other" (25): Bonsai puts the file twice in a row (`cat f f`). "First and last lines exchanged" (24): a line is lost or doubled.
- **In 9 runs Bonsai made up its input.** It never read the file it was given, wrote five to eight invented numbers over it and worked on those. All 9 got 0 of 8. A tenth had read the file, wrote over it later and got 2 of 8. It happened in two of eleven jobs, in every arm (1 `plain`, 3 `care`, 2 `look`, 3 `expect`). This destroys the user's data, so it is worse than a wrong answer.
- `awk` is missing in the sandbox. Bonsai reached for it in 145 of the 168 runs and had to find another way each time.

## Why the sentence did nothing

**Mostly it was not followed.** Of the chain parts whose input was still right when they were first written, Bonsai had said the right content beforehand in 44% with `expect`, and in 25% with `plain`. (All numbers, in order; numbered lists are missed, so these are lower bounds.)

**Where the right content had been said, mistakes were mended more often.** Same parts, all arms together:

| | Wrong at first | Mended by the end |
|---|---:|---:|
| Right content said before | 69 | 63 (91%) |
| Not said | 175 | 119 (68%) |

This is no proof that saying it helps: easy steps may be both easier to foresee and easier to mend. And it can fail in the open. `chain-8`, `expect`, seed 23: Bonsai writes down `95 95 20 20 98 98 ...`, runs `cat f f`, prints `95 20 98 91 ...` and calls it right.

## A correction

"It looks and does not see" in the plan was too hard. That count took in every part that was wrong only because the one before it was. Of the mistakes that were its own, Bonsai mended 182 of 244 (75%), without help. The trouble is the quarter that stays, because every later part is then wrong too.

## What could be tried next

Neither has been run, and both need new jobs and a plan of their own.

1. **The runtime compares, not Bonsai.** Sage asks for the expected lines, compares them with the file by itself and shows the difference. That takes away both the skipped expectation and the comparison done badly. It cannot help where the expectation is wrong too.
2. **A guard on the input.** Sage stops a command that writes over a file the request only reads, if it was never read. It is a rule, needs no model, and would have caught the nine runs.
