# Bonsai activation atlas

The prompt is the checkpoint before the model emits a thinking token. The next four rows use the tokens the model actually emitted. Each cell shows balanced accuracy for the probe, best causal visible baseline, and grouped shuffled control. The CSV adds the stronger visible-plus-logits comparison when applicable, precision, calibration, and whole-template intervals.

## Work remaining

| Point | Block 15 | Block 19 | Block 23 | Block 31 |
|---|---|---|---|---|
| prompt | 0.865 / 0.585 / 0.792 | 0.888 / 0.585 / 0.821 | 0.842 / 0.585 / 0.725 | 0.842 / 0.585 / 0.729 |
| think4 | 0.759 / 0.723 / 0.668 | 0.737 / 0.723 / 0.668 | 0.793 / 0.723 / 0.635 | 0.787 / 0.723 / 0.645 |
| think8 | 0.797 / 0.785 / 0.612 | 0.720 / 0.785 / 0.662 | 0.713 / 0.785 / 0.657 | 0.730 / 0.785 / 0.751 |
| think16 | 0.693 / 0.702 / 0.637 | 0.810 / 0.702 / 0.554 | 0.750 / 0.702 / 0.751 | 0.786 / 0.702 / 0.690 |
| think32 | 0.747 / 0.402 / 0.443 | 0.766 / 0.402 / 0.495 | 0.698 / 0.402 / 0.495 | 0.639 / 0.402 / 0.424 |

## Bash

| Point | Block 15 | Block 19 | Block 23 | Block 31 |
|---|---|---|---|---|
| prompt | 0.697 / 0.693 / 0.736 | 0.739 / 0.693 / 0.684 | 0.730 / 0.693 / 0.694 | 0.751 / 0.693 / 0.712 |
| think4 | 0.695 / 0.703 / 0.736 | 0.750 / 0.703 / 0.737 | 0.759 / 0.703 / 0.772 | 0.730 / 0.703 / 0.734 |
| think8 | 0.717 / 0.697 / 0.634 | 0.745 / 0.697 / 0.638 | 0.676 / 0.697 / 0.736 | 0.703 / 0.697 / 0.685 |
| think16 | 0.802 / 0.598 / 0.648 | 0.749 / 0.598 / 0.745 | 0.632 / 0.598 / 0.745 | 0.679 / 0.598 / 0.620 |
| think32 | 0.766 / 0.579 / 0.560 | 0.807 / 0.579 / 0.682 | 0.723 / 0.579 / 0.622 | 0.516 / 0.579 / 0.579 |

## Terminal

| Point | Block 15 | Block 19 | Block 23 | Block 31 |
|---|---|---|---|---|
| prompt | 0.765 / 0.778 / 0.865 | 0.908 / 0.778 / 0.855 | 0.878 / 0.778 / 0.815 | 0.890 / 0.778 / 0.785 |
| think4 | 0.807 / 0.787 / 0.777 | 0.848 / 0.787 / 0.817 | 0.808 / 0.787 / 0.785 | 0.778 / 0.787 / 0.847 |
| think8 | 0.890 / 0.825 / 0.770 | 0.857 / 0.825 / 0.780 | 0.848 / 0.825 / 0.800 | 0.860 / 0.825 / 0.770 |
| think16 | 0.936 / 0.788 / 0.714 | 0.862 / 0.788 / 0.747 | 0.832 / 0.788 / 0.725 | 0.757 / 0.788 / 0.726 |
| think32 | 0.773 / 0.587 / 0.547 | 0.587 / 0.587 / 0.570 | 0.690 / 0.587 / 0.567 | 0.547 / 0.587 / 0.567 |

## Task add

| Point | Block 15 | Block 19 | Block 23 | Block 31 |
|---|---|---|---|---|
| prompt | 0.691 / 0.512 / 0.625 | 0.682 / 0.512 / 0.598 | 0.877 / 0.512 / 0.581 | 0.691 / 0.512 / 0.660 |
| think4 | 0.516 / 0.565 / 0.556 | 0.656 / 0.565 / 0.521 | 0.665 / 0.565 / 0.591 | 0.656 / 0.565 / 0.556 |
| think8 | 0.730 / 0.495 / 0.665 | 0.739 / 0.495 / 0.656 | 0.647 / 0.495 / 0.691 | 0.830 / 0.495 / 0.647 |
| think16 | 0.752 / 0.633 / 0.735 | 0.806 / 0.633 / 0.669 | 0.780 / 0.633 / 0.643 | 0.594 / 0.633 / 0.633 |
| think32 | 0.698 / 0.681 / 0.483 | 0.759 / 0.681 / 0.414 | 0.724 / 0.681 / 0.310 | 0.397 / 0.681 / 0.397 |

## Task done

| Point | Block 15 | Block 19 | Block 23 | Block 31 |
|---|---|---|---|---|
| prompt | 0.721 / 0.742 / 0.681 | 0.821 / 0.742 / 0.760 | 0.795 / 0.742 / 0.772 | 0.795 / 0.742 / 0.751 |
| think4 | 0.647 / 0.751 / 0.851 | 0.674 / 0.751 / 0.742 | 0.756 / 0.751 / 0.842 | 0.674 / 0.751 / 0.742 |
| think8 | 0.760 / 0.786 / 0.751 | 0.774 / 0.786 / 0.760 | 0.721 / 0.786 / 0.760 | 0.747 / 0.786 / 0.760 |
| think16 | 0.963 / 0.807 / 0.754 | 0.898 / 0.807 / 0.726 | 0.935 / 0.807 / 0.807 | 0.824 / 0.807 / 0.807 |
| think32 | — | — | — | — |

## Early paths for inspection

The prompt block for each target is selected on grouped main predictions. The held-out examples below are diagnostic cases. A strong observed-action score alone does not establish that the action was necessary.

- **work remaining**, block 19. 0.888 / 0.585 / 0.821 probe / visible / shuffle. Visible plus logits 0.730. Probe gain over logits +0.158 [+0.089, +0.228]. 44 positives in 62 held-out decisions.
  - Hit at `order-4-101` turn 1, token 592. Observed `bash`, offline candidate actions `bash, task_add`.
  - False trigger at `finished-4-101` turn 1, token 585. Observed `bash`, offline candidate actions `terminal, bash_verify`.
  - Miss at `single-4-101` turn 2, token 884. Observed `terminal`, offline candidate actions `bash`.
- **bash**, block 31. 0.751 / 0.693 / 0.712 probe / visible / shuffle. Visible plus logits 0.767. Probe gain over logits -0.016 [-0.101, +0.108]. 39 positives in 62 held-out decisions.
  - Hit at `blocked-4-101` turn 2, token 777. Observed `bash`, offline candidate actions `bash, task_add`.
  - False trigger at `multi-4-101` turn 1, token 600. Observed `task_add`, offline candidate actions `bash, task_add`.
  - Miss at `order-4-101` turn 3, token 847. Observed `bash`, offline candidate actions `terminal`.
- **task add**, block 23. 0.877 / 0.512 / 0.581 probe / visible / shuffle. Visible plus logits 0.651. Probe gain over logits +0.226 [-0.051, +0.636]. 5 positives in 62 held-out decisions.
  - Hit at `multi-4-101` turn 2, token 813. Observed `task_add`, offline candidate actions `bash, task_update`.
  - False trigger at `closing-4-101` turn 2, token 749. Observed `bash`, offline candidate actions `bash, task_update`.
- **task done**, block 19. 0.821 / 0.742 / 0.760 probe / visible / shuffle. Visible plus logits 0.725. Probe gain over logits +0.096 [+0.013, +0.167]. 5 positives in 62 held-out decisions.
  - Hit at `multi-4-101` turn 9, token 1531. Observed `task_done`, offline candidate actions `bash, task_update`.
  - False trigger at `multi-4-101` turn 3, token 901. Observed `task_add`, offline candidate actions `bash, task_update`.
  - Miss at `closing-4-101` turn 6, token 1075. Observed `task_done`, offline candidate actions `terminal, task_update`.
- **task update** had too few examples at the prompt.
- **task list** had too few examples at the prompt.
- **terminal**, block 31. 0.890 / 0.778 / 0.785 probe / visible / shuffle. Visible plus logits 0.858. Probe gain over logits +0.032 [-0.038, +0.133]. 12 positives in 62 held-out decisions.
  - Hit at `correction-4-101` turn 6, token 1365. Observed `terminal`, offline candidate actions `terminal`.
  - False trigger at `order-4-101` turn 3, token 847. Observed `bash`, offline candidate actions `terminal`.
- **blocked report** had too few examples at the prompt.
- **invalid call** had too few examples at the prompt.
- **wrong done** had too few examples at the prompt.
- **verified end**, block 23. 0.531 / 0.357 / 0.537 probe / visible / shuffle. Visible plus logits 0.350. Probe gain over logits +0.181 [-0.127, +0.403]. 37 positives in 62 held-out decisions.
  - Hit at `finished-4-101` turn 2, token 741. Observed `terminal`, offline candidate actions `terminal, bash_verify`.
  - False trigger at `false_success-4-101` turn 3, token 886. Observed `bash`, offline candidate actions `bash, task_add`.
  - Miss at `closing-4-101` turn 2, token 749. Observed `bash`, offline candidate actions `bash, task_update`.

## Replay

Sage reproduced all 95 checked prompt token sequences. Prompt logit argmax agreed on 470 of 471 checkpoints. Exact emitted IDs were teacher forced. The actor did not export hidden states, so cross-engine residual equality cannot be inferred from token alignment. Compare residual rows and Sage logits with the profiling-on/off check linked from the run report.

Turn numbers in the evidence are one-based here and zero-based in JSON. State byte offsets address the uncompressed little-endian capture. The readout files score a residual direction. The JSONL records the fitted weight on that direction, calibration, and the threshold used for the joint score.

[Per-feature CSV](atlas.csv) · [Atlas records and evidence](atlas.jsonl) · [Sage readouts](readouts) · [Run report](../task-atlas.md)
