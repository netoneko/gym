# Plan: let it finish the sentence

Written 30 December 2026, before the rewinds of `independent-1` and `order-1` were read. Nothing here has run. Background: [profiler.md](profiler.md), section 8.

## Question

In one job Bonsai's list hung on a comma or a full stop. If the runtime lets it go on after the full stop, does it **make** the list, or only promise one? And does the job get done better?

## When to run it

If at least one of the two open rewinds also turns on a single word (48 tries on each side, p < 0.01). If neither does, `multi-2` is one job's story; then only part A is worth doing.

## A. Is the promise kept? (old job, exploratory)

`multi-2`, from the word before the full stop, tries played to the end of the job with real tools in the sandbox. Count, for the tries that promise a list: how many call `task_add` at any later time. The recorded runs say little: the promise was kept in the two cases that could be checked.

## B. The test (new jobs)

- **Jobs:** new ones, written and frozen with their graders before any run: 12 with several parts, 6 with one part, where a list is needless. None of the old jobs. A second reader checks them first.
- **Arms**, same seeds in each, 6 seeds a job:
  1. stock;
  2. **go on**: the thought is about to end, and no list was mentioned in it: the last full stop becomes ", then" and Bonsai goes on, once a turn, only in the first turn;
  3. **go on, other words**: the same place, but the full stop stays and " Also," follows. Tells whether any extra thinking does it;
  4. **reminder**: one sentence about the checklist at the end of the request.
- ", then" names no list and no tool. The rule does not look at how many parts the request has, so the jobs with one part show its harm.

## What is counted

1. Main: jobs with several parts in which `task_add` is called at all, arm 2 against 1, paired by job and seed.
2. Jobs right by the grader, which is never shown to Bonsai.
3. Lists made in the one-part jobs (needless).
4. Promises of a list that are not kept.
5. Words and seconds.

## What would count against it

Arm 3 does as well as arm 2 (then it is more thinking, not the comma); lists are made but jobs are not done better; needless lists rise as much as useful ones; or the reminder does the same for less. Any of these is reported as the result.

Jobs, not tries, are the unit for intervals: 12 jobs can show a large effect only.

## Added at 23:20 the same day: which word?

Kirill's idea: not only ", then", but "also", "now", "therefore", and after that the dictionary: which words turn a thought toward a tool, toward more thinking, toward the end? Later the same on Mistral and LFM3: do small models turn on the same words?

**C. Words, exploratory, old jobs** (`experiments/intent/words.py`): after the last full stop of `multi-2` (a list was lost there) and `order-3` (none was ever there): nothing, 12 words of going on (Also, Now, Therefore, Then, Next, First, But, So, Wait, Hmm, However, Finally), 3 plain ones (Blue, Table, Seven); 16 tries each, seeds not used before. With 32 rows some will look good by luck. What it may do is choose at most two words as further arms of B, which is run on new jobs. Arms 1 to 4 stay.

**D. The dictionary:** the words Bonsai itself finds likely at such a place, each forced, with the same count. Then each word has a place on three axes: tool, more thinking, end.

**E. Other models:** each one with its own prompt format, its own thoughts and its own places; the comparison is of *what a word does* (the order of the words on the three axes), not of vectors. Vectors of two models can only be compared through a map that is fitted on other text, against shuffled pairs and an untrained model. Words with the same effect in two models would also follow from the same training text; that alone is not a Platonic form.

## Outcome of the condition, 23:30

Neither `independent-1` (p = 0.08) nor `order-1` (p = 0.36) turns on a single word. **Part B is not run as written.** Part A stays. C was started before this was known and is finished as an exploration; a new test on new jobs would need its own plan.
