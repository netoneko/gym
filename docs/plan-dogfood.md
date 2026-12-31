# Plan: GLM hunts with Socrates

31 December 2026, written while the trial on another case ran and before any main run. Track B of the [brief](gymvm-parallel-experiments-brief.md). Files: `experiments/dogfood/`, frozen in `frozen.sha256`.

Bonsai failed a job. Can GLM, with the debugger, find a place from which Bonsai does it right by itself, with fewer tries than by lot? And what is in the way when somebody works with Socrates in earnest?

## Cases

Eight of the 66 failed chains of [look.md](look.md), by the rule in `cohort.py`, two of each class: input made up, first and last line exchanged, every line twice, other. Eight different jobs. List, windows and hashes: `cohort.json`. One was left out as too long, by the rule. These runs are known. They say what is possible, not how often it works on new ones. Four successes as a control were left out to save time.

A window goes from the turn at which everything before the first wrong part held to the last turn that wrote that part. A place is a turn and a number of words in steps of 16. All arms have the same window and are told it.

## Arms

| | Place and seed | Changes |
|---|---|---|
| `unguided` | by lot | none |
| `glm` | GLM | none |
| `glm-edit` | GLM | up to 8 words forced into a thought once a try, or values set or scaled |

Each arm and case: 8 tries (one that is begun and left counts), 6,000 words of Bonsai, 60 GLM messages, 25 minutes, whichever is first. GLM starts from nothing in each. GLM-5.3, thinking `medium`, has five tools: read a turn, go to a place, one line for Socrates, diary, give up. It has no shell and no files. It sees the request, what Bonsai wrote and the receipts, not the tests, the class, the reference or other runs. It is told that the session ends by itself when a try did what was needed.

GLM must not give the answer: words with a shell command or a shell sign are refused, and so is anything after the thought. What is forced is read afterwards. If it holds the solution in plain words, the case counts as told, not as recovered.

## What is a success

A **try** is one branch, up to the end of one command, which runs in a copy of the sandbox as it was at that turn. It is right if afterwards every part up to the first wrong one holds. For made-up input: if the input is whole, and it was read or the first part holds.

That is one decision, not the job. For every right try the job is then finished by the ordinary runner in llama-server, three seeds, and counted apart. A swap may need several commands and then cannot be right in one try; Socrates ends a branch at its first action.

## Measures, all described only: eight cases decide nothing

1. Cases recovered, and tries and words of Bonsai to the first right one, by arm and class.
2. Whole jobs finished after a right try.
3. How far back GLM went: turns and words before the wrong command.
4. GLM's messages, words and time, and the time in Socrates.
5. Every changed try is run again from the same place and seed without the change. Only a try that is right with the change and wrong without it says anything for the change.
6. From GLM's diaries: what was in the way, ordered by what it cost.

No direction in the activations is claimed. Token ids of all branches are kept, so that states can be computed later for pairs from the same place.

## Known differences

- Socrates draws with other random numbers than llama-server. A branch is compared with an unchanged branch, never with the recording.
- A turn may have 768 words in Socrates, 1,024 in the recording.
- Socrates runs on another machine and GPU (Vulkan on both), the sandbox on the one where the runs were recorded. A run is only used if its commands gave the recorded output again; listings with times are excepted.
- `chain-3-plain-22` was run once with `unguided` to see that the parts fit together. Its lot is fixed by its name, so the main run repeats it.
- Two things were added to Socrates for this: he opens recorded `bash` jobs, without running anything, and `force`.

## Changed after the trial

Trial on `chain-8-expect-23`, not one of the eight. `glm` was right at the first try; `glm-edit` used 60 messages and was not. Changed: every branch that is begun counts (GLM had looked at the first 16 words of many and left them); a mistake of the runner that refused words after a finished try; thinking set to `medium`, as without it the first message ended at the limit with nothing done.
