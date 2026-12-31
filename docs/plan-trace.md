# Plan: what the layers hold on the way to a right and to a wrong command

Stages A and B of the [activation brief](briefs/activation-rewind-brief.md). Written before anything was recorded for it. C (does a signal choose a better place to go back to) and D (changing values) are **not** part of this.

**The recorder** is `sage-profile --odds` on the exact tokens of finished tries (`experiments/dogfood/trace.py`). Nothing is chosen anew, so it cannot change a try. Checked on three tries: with and without listening the same best token, score, entropy and state after every token, and the state at the end is that of the live run, bit for bit.

**Recorded:** all tries of the [rewind study](plan-back.md) and of the [temperature study](plan-warm.md). `l_out` after layers 2, 8, 14, 20 and 26, for every fourth token and the landmarks (first token, close of a thought, begin of a call, last), as 32-bit floats; for every token entropy, distance of the two best, log odds of the chosen. About 3 to 4 MB a try. The running memory of the 24 memory layers cannot be read; nothing here speaks for it.

**Groups.** Tries of one place have the same past. Right and wrong ones of **the same place** are compared, so neither the job nor the length of the prompt can tell them apart. Only places with at least one of each count.

**Landmarks**, both before the command that ends the try is written: (1) the close of the last thought, (2) the begin of the last call. Before the first other token all tries of a place are identical, so the place itself can only say how good a place is, not which try succeeds.

**Measures.** For each landmark and layer: within a place, how often a right try scores higher than a wrong one (0.5 is chance), for
- a direction, right minus wrong mean after taking off the place's mean, learnt from the other jobs and never from the same one (ridge, one strength fixed at 1 on scaled features);
- cheap signs known at the same moment: mean entropy so far, smallest distance so far, log odds of what was chosen so far, number of tokens, number of looks. The same ridge on these five together is the thing to beat.

Interval: jobs are drawn again. Twenty runs with right and wrong shuffled within places show what this much searching gives by luck.

**With seven jobs this describes, it proves nothing in general.** If the direction does not beat the cheap signs in more than one layer and at both landmarks, activations are not the next step. If it does, new jobs are frozen before anything is built on it.

**Changed on 31 December, before the recording: it is made on the yoga** (Akuma, HIP), while ryzen runs the temperature study (Kirill's wish). The tries are ryzen's; the yoga reads the same tokens. Three tries were recorded on both: the values after the five layers differ by 0.4 to 1.4% (median of the relative distance; at most 8%), against 104% between different tokens; the best token is the same at all 401 places, the log odds of the chosen differ by at most 0.08. So the state at the end is no longer ryzen's bit for bit. All tries that are compared are recorded on the same machine.
