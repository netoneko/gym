# Claude plays debugger alongside GLM (31 December)

**Exploratory, no comparison of the two.** The user asked for it. Claude wrote the harness, knew what is tested, had seen earlier attempts at chain-9 and chain-11, and had no limit on tries. GLM had its usual 8. "Right" is one command, not the whole job. The records: `evidence/dogfood/alongside/`; the seat: `experiments/dogfood/play.py`.

| Failed run | Claude | GLM | GLM with changes | At random |
|---|---|---|---|---|
| chain-2-plain-21, the same `grep` 88 times | try 6, unchanged | **try 2** | no | no |
| chain-11-plain-23, swap first and last line | **try 20, with our words** | no | no | no |
| chain-9-plain-21, swap first and last line | no, 56 tries | no | no | no |
| chain-1-look-21 | void | void | void | void |

GLM and chance on chain-9 and chain-11 are from the stopped experiment.

## What was seen

- **chain-2: where one goes back to matters.** Most of that turn is the loop itself. Places by lot fell into it 8 times of 8. GLM and Claude both went to its beginning.
- **chain-11: Bonsai does not say what the file should look like.** 12 unchanged draws were wrong (8 seeds, four of them run twice). "Let's write mango.txt out first:" was taken as an order: 3 of 3 wrong. "Let's see, mango.txt should contain" gave 1 right of 5; Bonsai went on with "804, then lines 2-16, then 4" and wrote the command for it. Two of the other four cut the middle correctly and joined it wrongly. The same seed without the words was wrong.
- **chain-9: Bonsai does say it, rightly, and still writes the wrong command.** 45 unchanged draws: some 35 look at the file first, and every one that writes is wrong. In most of those the middle keeps an end. "First, last and middle lines:" gave 0 of 11; one of them cut the middle correctly and joined it wrongly.
- So the two swaps fail at different steps, and one sentence is not a cure. Two runs; a guess for a later test, no finding.

## What is wrong with the harness

- **A run whose files were right in between counts as rescued by doing nothing.** In chain-1 all parts hold before 17 of its turns; chance won there with `cat`. Such places must be left out. Checked: chain-2, 5, 8, 9 and 11 have none.
- **A look at the file counts as a failed try.** The window is one command, so the harmless majority of chain-9 was scored wrong. The next plan should let a branch go on until it writes.
- GLM is told to use `\s` in forced words, and the filter refuses every backslash.
- Chance draws places evenly over words, so long turns and loops get most of the tries.

## The machine

Bonsai on the yoga's CPU reads about 13 words a second, on its GPU 138 under Pop and 223 under Akuma (one short session, HIP). Kept states made the CPU usable: a place is read once.

Under Akuma the chip reached 96 °C after four minutes of tries, with the fans at full speed, and a guard of ours rebooted the machine. The record of chain-9 was lost with it; what is left is the screen.
