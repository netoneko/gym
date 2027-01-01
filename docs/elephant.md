# The Tower of the Elephant: first run

1 January 2027. Bonsai 9B on the yoga, everything joined, seed 1. Text, prompt and rubric: [experiments/elephant](../experiments/elephant/README.md); rubric and key were committed before the run (f82b76d). Raw run: [evidence/elephant/1](../evidence/elephant/1).

**69 of 100 by Claude, 80 by GLM, and not passed.** He read the whole story and wrote a complete report. He did not finish within 600 s, he has the fate of Yara the wrong way round, and most of his line numbers are wrong.

| | Claude | GLM | |
|---|---:|---:|---|
| Plot | 18 of 30 | 25 | 6.5 of 11 pivotal events; ending 4 of 6 |
| Timeline | 18 of 30 | 20 | 12 of 14 for cover, 2 of 6 for order, 2 of 6 for causes, 2 of 4 for keeping the told past apart |
| Characters | 17 of 20 | 19 | |
| Themes | 13 of 15 | 13 | real incidents, quotations word for word right |
| References, artifact | 3 of 5 | 3 | 9 of 28 citations fit |

The remarks are Claude's, who also built the apparatus. GLM graded with the same text and rubric and without seeing Claude's marks or whose report it was. The two agree on every serious mistake and on 9 of 28 citations. Most of the difference is in the plot: two pivotal events, the Kothian's talk and his death, are only in the timeline and not in the summary, and Claude gave nothing for them there. GLM's first try was cut off by our limit on its length and gave no marks; this is the second.

## What he got right

The Kothian and his death, the lions and the powder, the climb, the spider, the tortured being from Yag and its three hundred years, the heart and the blood in the gem, the fall of the tower at dawn. His long quotations are exact.

## What he got wrong

- **Yara.** In the story he shrinks, is drawn into the gem, and the freed being hunts him there (868-912). In the report Conan "uses the gem's power to reverse Yara's transformation", and the gem's end is "freeing Yara from his prison".
- **Taurus** is met in the tavern and "witnesses the attack". He is met in the garden (246-293). This is invented. Nor do the two of them kill the guard; Taurus did that alone, before they met.
- **Poison darts.** Conan wonders about darts (544) and drops the thought; it was the spider's bite (580-582). The report says "poison darts from a giant spider".
- **Order.** The dead soldiers come before the being; in the story they come last but one. The guard is found after he has met Taurus; in the story before.
- The sixth lion is missing, and so is the message that Conan gives to Yara.

## The line numbers are his reading windows

The thirteen entries of the timeline carry the ranges 0-73, 74-149, 150-207 and so on to 827-893. Those are the windows of his first thirteen calls of `read_file`, one for each event, in order. Only the first two fit. He numbered the events with what he had at hand and did not look anything up.

## Reading and time

- **14 reads, 728 of 728 lines with text, none twice.** The story is 13,481 tokens.
- The first report was written at 360 s with every line of the story still before him. **So none of its mistakes comes from compaction or from something cut off.** What exactly caused them, we do not know.
- Compaction came right after, its first time with a real model: 18,548 tokens to 12,168, in order, the six oldest reads left.
- He was asked to check the report against the story. He read the report again, wrote it a second time, byte for byte the same (1,855 tokens, 77 s), and counted its words. He never went back to the story.
- No rule fired, no rewind.

| Seconds | |
|---:|---|
| 264 | reading whole prompts again, three times |
| 152 | reading what was new |
| 191 | writing |
| 16 | the rest |

**192 of those seconds are a fault of ours.** One whole reading was due after the compaction (72 s). The other two (100 s and 92 s) came because Socrates had thrown away the state he needed. With them the run would have had about three minutes more. It would not have made the report better by itself: it was finished at 360 s.
