# Plan: how far back must one go to repair a decision?

Written and frozen before any try. Exploratory: seven failed runs, all chosen because they failed.

**Question.** At the place in `chain-9` where 16 tries gave 0 repairs, was the mistake already made? If going back further gives more right commands, the decision falls in between.

**Places** (`experiments/dogfood/places.py`, list in `places.json`): the first bad write of a run, and from it back: half the command, the call, the close of the thought, 3/4, 1/2 and 1/4 of the thought, the turn's start, the start of the turns 1 and 3 before if they are in the window of the first study. 50 places. `chain-1-look-21` is out: Diogenes passes at its bad write. In `chain-2-plain-21` the last turn ran on until it was cut and wrote nothing; it stands for the bad write.

**Tries.** Seeds 1 to 8 at every place, the same for all, nothing forced, up to 4 commands. 400 tries, about an hour, ryzen with Vulkan, reuse `aligned`, 1,024 MB. Seed by seed through all places, so that an early stop leaves all places with as many tries.

**Right:** at the first write of the file or of an input, all parts up to the wrong one hold and the inputs are whole.

**Main comparison:** `start` minus `call`, share of right tries, by case, then the mean of the seven with a 95% interval from drawing cases. All places are shown for each case; the rest is description.

**Guess, before:** at `call` under 10%, at `start` 20 to 40%, most of the rise inside the thought. In `chain-9` still under 20% at the start.

**What it cannot say.** Whether the whole job then ends right: a try ends at its first write. If there are right ones, going on from them, and from as many wrong ones, is a second stage with its own plan. The odds of the words are not recorded. Text before a place stays as Bonsai wrote it, so a late place also holds more of the wrong thought: distance and content cannot be told apart here. Known beforehand: 0 of 16 in `chain-9` at token 48.

**Stop** early only if tries cannot be repeated: seed 1 at three places is run twice at the end, and must give the same words.
