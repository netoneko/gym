# Plan: the receipt shows what was written

31 December 2026, written while the pilot ran, changed after it and before any main run. Track A of the [brief](gymvm-parallel-experiments-brief.md). Files: `experiments/fuse/`, frozen in `frozen.sha256`.

Bonsai writes a file, gets an empty receipt, and spends a whole turn on `cat` of that file. Does it save time, at the same quality, if the runtime puts the file into the receipt?

## How large it can be

Sol's count was made again from its description (`scan.py`, `evidence/fuse/scan.txt`): 873 such pairs in the `look` runs (Sol: 874), 5.96% of the time; in `plain` 178 pairs and 5.67%; in the `lists` runs 60 pairs and 0.57%.

Two things follow, and both were known before the plan.

- **The gate of 5% is close to all there is.** For `plain` chains nearly every `cat` would have to go.
- **Whole runs cannot show 5%.** Two runs of the same job and arm differ by a factor of about 1.46 (spread 0.38 on the log scale, `noise.py`). 16 chains and 3 seeds give an interval of about ±15% (`evidence/fuse/noise.txt`). So a second measure was added that compares at the same place.

A first look at 8 old places (`would.py`, `evidence/fuse/would.jsonl`, stopped early): with the bare receipt Bonsai ran `cat` 8 times of 8, with the file in the receipt once. The look is no part of the result.

## Arms

| | System text | Receipt |
|---|---|---|
| `stock` | as in `look`, `plain` | output and exit status |
| `prompt` | + When a command writes a file that you want to check, print the file in the same Bash command. | the same |
| `fusion` | + After each command, the runtime also lists the plain files that it created or changed, with the content of small ones. | + the files written |
| `quiet` | as `stock` | as `fusion` |

The sentence of `fusion` only says what the receipt holds. That a sentence alone changes the time is not ruled out: in `look` three sentences cost 10 to 21%. The first look has the sentence without the file (`told`): 7 of 8 still ran `cat`. `quiet` is there to tell the two apart; the brief asks for such a control.

The receipt (`receipt.py`): plain files that are new or have another size, time or inode after the command. Content if it is UTF-8 text of at most 1,024 bytes, 4,096 bytes a receipt, 8 files. Otherwise name, size and the reason. Content that the command itself printed is not shown twice. No link is followed, nothing outside the box is opened, nothing is written. Tests: `test_receipt.py`.

## Jobs

24 new ones: 13 chains of 4 to 10 parts from nine numbers, 3 chains that begin with 300 numbers and do not fit into the receipt, 8 mixed jobs of 5 to 14 parts. Twenty kinds of step; some write two files, some write a file and change it again. Every part has a hidden test that fails before the reference and holds after it. Seeds 31, 32, 33: 288 runs. All arms of a job and seed run on one machine, one after another, in turning order.

## Measures

`seconds` is the model, the commands and the looking for changes. Grading is not in it. Failed runs count like all others.

1. **Main: the same place.** Every silent write in the finished `stock` runs is made again, and Bonsai goes on from there three times (`bare`, `shown` as `fusion`, `quiet`), to its next write, its answer, or 6 turns (`steps.py`). Seconds, `shown` minus `bare`, places averaged in a job, chains. Fusion saves time if the 95% interval is below 0.
2. **Whole runs:** seconds, `fusion` / `stock`, seeds averaged in a job, chains; mixed jobs apart. This is the brief's main measure. The gate is a median of at least 5% with the interval on the side of a gain. If the interval holds both 0 and -5%, the answer is "not decided", not "no".
3. **Quality:** share of parts right, `fusion` minus `stock`, in whole runs, and parts gained in the step. "No worse" is claimed only if the interval stays above -5 points.
4. `prompt` and `quiet` against `stock` and `fusion`, the same way: does one sentence do as well, and is it the file or the sentence about it? Second, not the test.
5. Described: turns, calls, words written and read, `cat` turns, bytes and milliseconds of the receipt, reasons for stopping.

**Fusion is recommended only if 1 shows a gain, 2 does not show a loss, and 3 shows no harm.** If Bonsai still runs `cat`, or the longer text eats the gain, that is the result.

## The pilot, and what was changed after it

Six jobs, two seeds, 36 runs (`evidence/fuse/pilot.txt`). The wrapper showed what was written, 10 ms and 1.3 KB a run. `cat` of a file just written fell from 2.2 to 0.6 a run. **`fusion` was slower than `stock` all the same, by 23%, in six jobs of six**, with 32% more words; `prompt` by 30%. Six jobs decide nothing, but this speaks against fusion and is written down before the main runs.

Changed: the arm `quiet` was added, because a sentence alone cost 10 to 21% in `look`. The limits of the receipt stay as they were.
