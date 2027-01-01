# Plan: a check before he hands it in

2 January 2027, written and frozen before the runs; yoga, two hours from 01:14. The brief is Kirill's. Evidence behind it: `b14b1b6`. Jobs, graders, runner: `experiments/stabilization`, sums in `frozen.sha256`.

**Question.** Does Bonsai see a mistake in somebody else's run more reliably than in his own? If so, can a cheap check before the answer get some of that, and how much more does GLM get?

**Jobs.** *Known:* the ten wrong runs of `docs/nl3.md` and five right ones (fs1-52, nl-7800, nl-6404, fs1-32, nl-10038), replayed from their receipts up to the answer: his messages as they were, his commands run again in a fresh machine; `differs` says where that printed something else. They were picked by how they ended, so they show what is possible and no rate. *New:* ten, in the same four kinds (3 folders within folders, 3 exact requirements, 2 nothing else may change, 2 reading what is there). What they ask for is a file or a state of the folder, so a grader can read it; an answer in words decides nothing. The graders take the solution and refuse the untouched folder and 44 plausible wrong solutions.

**Bonsai.** As in the 63 tasks: stock 9B, seed 1, 0.7 / 0.8, 24,576, six tools, deterministic compaction, nobody steps in, 300 s. One run per new job. The moment before his first answer is taken is copied: messages, memory, `/testbed`, `/tmp`, `/root` with modes and both times.

| | From that copy |
|---|---|
| Base | the first answer and the folder as they are |
| A | the brief's note, word for word; 3 turns with calls, 45 s, 1,024 tokens |
| B | a fresh Bonsai with the request, the commands with what they printed, the answer, and a copy of the folder that is thrown away; bash, python, read_file; 2 turns with calls, 30 s, 768 tokens; a verdict as JSON. On a no with something unmet and an output that shows it: that goes to the first Bonsai, who gets what A gets. Anything else leaves the first answer |
| C | as B, with GLM-5.3 (low effort) as the judge; 30 s |
| CR | where C says no and names the command the mistake rests on: he goes back to before it, with the same words. The machine stays as it is. It differs from C in the place and in the words he samples, so it does not show what the place alone is worth |

Judges see no thoughts of his, no grader, no solution, no other arm. When calls are used up, the last turn says so and a further call is not run. Judge and correction count within the 300 s. If the chance to correct ends without a new answer, the first answer stands, with the folder as it then is.

**Counted:** right within 300 s, on the same jobs: base, A, B, C, CR; saved, spoiled; wrong yes and wrong no of the judges; seconds and tokens on top. For the known jobs the answer is words, so there `right` is a match of words and every one is read by hand too; both are reported. New jobs: the frozen grader stands whatever reading says.

**Worth a larger run:** two more right than base and none spoiled. Ten jobs prove nothing either way. Nothing is turned on by default from this.

**My guess (Claude), before:** base 6 of 10. A saves 0 or 1. B says no to fewer than half of the wrong ones and wrongly to one right one. C finds most, and half of those get fixed.

**Known before the freeze:** one trial of two known jobs. In it GLM accepted nl-7813 (`food` became `bard`), and Bonsai as a judge ran out of his 30 s. Nothing was changed after it. Also: our memory reads every file to see what changed, which counts as an access; here the access times are put back (nl-10395 asks for them).
