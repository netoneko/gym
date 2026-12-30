# Bonsai's stop neurons, and no judgement neurons yet

30 December 2026. Which single neurons of the 9B go with making a list, with stopping, and with being right to stop? Plan: [neuron-map-plan](neuron-map-plan.md). The search `experiments/atlas/neurons.py` was committed before the recording existed; only a repeated sort was taken out of its loop afterwards, for speed. `neurons_check.py` came after the result.

**Read at the end of the prompt, before Bonsai has written a word.** 392 prompts from 36 kinds of job, then 62 from 12 kinds it was not fitted on. 12,288 neurons in each of 8 layers (3, 7, ... 31), so 98,304 candidates. Best 20 chosen on the first set, tested once on the second. A score of 0.5 is guessing, 1.0 orders every pair right.

| Question | Examples (kinds of job) | Best 20 on the first set | Luck gives (95 % below) | Unseen jobs, together | 20 random neurons |
|---|---|---:|---:|---:|---:|
| **Will it stop now?** | 70 stops (36) | **1.00** | 0.78 | **1.00** | 0.70 |
| **Is it right to stop?** | 11 wrong stops (6) | 0.95 | 0.97 | 0.83 | 0.56 |
| **Will it make a list?** | 4 lists (3) | too few | | | |

- **Stopping: found.** Layers 19 to 31, most in 23 and 27 (`23.9261`, `27.2012`, `19.6906`). With a threshold set on the first set they catch 92 % of the stops on unseen jobs, with 16 % false alarms.
- **It is more than a clock.** On unseen jobs the number of the turn orders 0.71 and the length of the prompt 0.74. After the first turn: 1.00 against 0.64. Where all work is done and Bonsai either stops or keeps checking: 0.81 against 0.61.
- **They fire for wrong stops too,** 1.00 on both sets (8 and 3 kinds of job). They say what Bonsai is about to do, not whether it should.
- **Judgement: not found.** The search does no better on the first set than on shuffled labels. 0.83 on unseen jobs rests on 3 wrong stops. It is no evidence against such neurons either; it needs far more wrong stops.
- **Lists: cannot be answered** with this data, since Bonsai hardly ever makes one.

The whole-layer readout agrees (`second.py`): layer 15 knows how much work is left, but on unseen jobs counting commands is as good (both 1.00), and in 17 wrong stops it noticed the missing work twice.

## What it is good for

A stop can be foreseen before the thought is written. [Specter](https://github.com/netoneko/gym/blob/main/docs/sage-jit.md) could then ask for the review at once, without writing an answer first and throwing it away. That saves time and corrects nothing by itself. A false alarm costs one needless review.

## To attack

- The best neurons are correlated with the next act; nothing here shows that they cause it. Nothing was pushed.
- The labels come from one round per job and one seed for most. Pairs are between kinds of job, not inside one.
- Read with Sage's own replay of the recorded text; Prism's own server was not read.
- Every fourth layer only.
- The rows "after the first turn" and below were looked at after the map, on the same unseen jobs.
