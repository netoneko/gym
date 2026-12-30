# Is "work remains" really in the state? A recheck

30 December 2026. Saved data of [experiment 1](task-management-map.md), no new runs. `experiments/task-management/recheck.py`. A look back at known data, so it needs the new cases of the task atlas to confirm it.

**Yes, and more clearly than first reported. But it shows what the model believes. Where the model is wrong, the state is mostly no better than a coin.**

## Why look again

The first result, 80.0 % against 57.5 %, had three weak points. The state at the end of a prompt is the same in all three repeats, so its 120 episodes were 40 prompts from 5 templates. The text baseline was a bag of words. And one threshold was used for all kinds of task.

## What was done

All 120 prompts of 15 templates, one row each, every template held out in turn. The measure is made for the matched pairs: does the variant with work left score higher than its finished twin? 0.50 is guessing. Intervals resample whole templates. `progress` has no such pairs and is not in.

| Read from | Template held out | Whole family held out |
|---|---:|---:|
| Words of the prompt (first study) | 0.66 (0.46 to 0.84) | 0.68 (0.46 to 0.87) |
| Character pieces of the prompt | 0.62 (0.42 to 0.82) | 0.63 (0.47 to 0.80) |
| Layer 0 | 0.45 (0.28 to 0.63) | 0.43 (0.27 to 0.62) |
| Layer 7 | 0.75 (0.58 to 0.88) | 0.67 (0.47 to 0.85) |
| Layer 11 | 0.87 (0.67 to 1.00) | 0.67 (0.40 to 0.93) |
| **Layer 15 (chosen before the first study)** | **0.95 (0.87 to 1.00)** | **0.87 (0.67 to 1.00)** |
| Layer 19 | 0.98 (0.95 to 1.00) | 0.85 (0.67 to 1.00) |
| Layer 23 | 0.98 (0.95 to 1.00) | 0.80 (0.60 to 1.00) |
| Layer 31 | 0.88 (0.73 to 1.00) | 0.80 (0.60 to 1.00) |
| Layer 15, labels swapped inside pairs | 0.50, 95 % below 0.60 | 0.51, 95 % below 0.62 |

- **It is worked out on the way up:** nothing at layer 0, most of it by layer 15. That speaks against a leak from the wording.
- **It carries over to kinds of task it was not fitted on.** The first study found that it did not (41 %). It had asked for one threshold for all; the direction carries over, the zero point does not.
- The text baselines are simple. A careful reader would get every pair right from the text; so this is understanding of the text, not knowledge beyond it.

## The catch

| Prompts | Character pieces | Layer 15 | Layer 23 |
|---|---:|---:|---:|
| The model starts right (108) | 56 right | 89 right | 97 right |
| The model mostly starts wrong (12) | 9 right | 7 right | 5 right |

The state goes with the model's own belief. When it misreads the situation, the state has misread it too. Twelve prompts are few, but the first study saw the same.

## What it means for hot paths

- **Good candidate:** predicting early what the model is about to do, to save work.
- **Poor candidate:** an alarm that catches the model's mistakes. For that, checks on the files and the log are needed.
- **Steering is open.** The direction exists and carries over; whether pushing along it changes what gets finished is untested. Pushing "work remains" also risks needless work.
- **For the atlas:** score matched pairs, calibrate for each kind of task or use the change against an earlier state of the same run, and list the model's wrong starts separately every time.

The small gain of entropy and state movement over counting ([sage-stats.md](sage-stats.md)) is no contradiction. That asked whether a command would bring a new line, which depends on the outside world; this asks what the model has understood.
