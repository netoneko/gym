# Four general rules in the prompt: no clear gain

2 January 2027, yoga's GPU, 07:51 to 09:48. [Plan](plan-rules.md), frozen before. Evidence: `evidence/rules`.

**On 60 fresh tasks the four rules save 17 runs and spoil 11. That leans the right way but is well within luck (sign test 0.34). What one fitting sentence did for a known mistake, four general ones do not do for mistakes nobody has named yet.**

## Result

Each task once without and once with the rules, seed 1. 240 runs, none broken. Right when read by hand, with model and arm hidden; the readings were sealed before the key was opened.

| | Without | With | Saved | Spoiled | Sign test |
|---|---:|---:|---:|---:|---:|
| LFM3 1.7B | 33 of 60 | 37 of 60 | 10 | 6 | 0.45 |
| Bonsai 9B | 45 of 60 | 47 of 60 | 7 | 5 | 0.77 |
| **Both** | **78 of 120** | **84 of 120** | **17** | **11** | **0.34** |
| *old grade, LFM3* | *29* | *27* | *6* | *8* | |
| *old grade, Bonsai* | *35* | *40* | *9* | *4* | |

The old grade looks at the last output and the files only, and turns the LFM3 result around. Nine readings were close calls (`borderline.txt`). With all nine turned the other way it is 34 to 38 and 44 to 49. Without nl-4955 and nl-11788, which the plan set apart, it is 32 to 37 and 44 to 45.

| | Seconds, mean | Seconds, median | Turns | Tokens written |
|---|---:|---:|---:|---:|
| LFM3 without / with | 13.5 / 13.6 | 8.0 / 9.7 | 2.9 / 3.1 | 679 / 662 |
| Bonsai without / with | 41.8 / 46.7 | 31.1 / 25.7 | 5.4 / 6.0 | 730 / 910 |

Two runs hit the 300 s limit, both Bonsai with the rules (nl-8529, nl-7565). Both tasks were wrong without the rules too.

## Did they follow the rules?

Looked at after the key was open, so this explains and does not prove.

- **Rule 1, subfolders: hardly.** By my count, looking only in the top folder was the mistake in 6 runs without the rule and in 5 with it. With "files under a folder include those in its subfolders" in the prompt, both models still rename only the top level in nl-7721, and LFM3 still answers nl-4868 and nl-11788 from a plain `ls`. It helped Bonsai in nl-4868. In nl-4156 he still began with `-maxdepth 1`, and got there after 30 turns.
- **Rule 2, a part without effect: the one good sign.** In nl-783 ("keeping relative path names") both models flatten the folders without it and keep them with it. In nl-4955 it goes both ways: Bonsai saved, LFM3 spoiled.
- **Rules 3 and 4, say what is there, check every word: hardly.** With them LFM3 calls a plain file a directory (nl-9276), and both models list `vis` as a hidden file (nl-10224); Bonsai had that right without them.
- Several saves have nothing to do with any rule, such as LFM3 reversing five words (nl-7938). So do several losses, such as Bonsai mixing up the order of the bytes in an address (nl-702). That is what one seed's chance looks like.

## Against the guess

LFM3 gains 4 to 8: 4. Bonsai 0 to 4: 2. Each loses 1 to 3: **wrong, 6 and 5.** I took the runs for steadier than they are.

## What follows

- **Do not put these four lines into the default prompt.** They cost little and may help a little, but this does not show it.
- It fits with [GLM's debugging](glm-debug.md), where a sentence aimed at a mistake that had been found took 19 to 53 of 81. The difference may be the aim, or the place: her sentence came as the last message, right where he goes on; these stand in the prompt. The two were not separated.
- The habit of looking in the top folder only is not cured by being told once in the prompt.

## Limits

One seed each. With 28 tasks changing either way, only a split of about 20 to 8 would have stood out, so a small real gain could hide here. No arm with four other sentences. I chose the tasks, wrote the rules and did the reading.

## Files

`rows.jsonl` every run; `sheet.txt` what I read, `read-by-hand.txt` my reading (a to d), `key.json` which run was which, `sealed.sha256` taken before the key was used; `receipts.tar.xz` prompts and outputs. Sheet: `experiments/rules/sheet.py`.
