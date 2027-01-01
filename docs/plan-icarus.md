# Plan: GLM and Sol guide Bonsai out of trouble (draft, not frozen)

The order is in [the brief](briefs/gym-icarus-file-tools-and-live-strategies.md). This page says what is decided and what is
built. Nothing has been run with a guide yet.

## The question

GLM and Sol can surely see that Bonsai is going round in circles. That earns nothing here. **Can they bring it to the
right answer by choosing how it recovers?** So every arm, the blind ones too, is told where Bonsai got stuck and in what
way, and only a right end state counts.

## The seats

- GLM sits on the yoga under Akuma, through goose. Sol sits on ryzen, through codex. They do not see each other's work.
- A seat has seven commands: `observe`, `strategies`, `switch(strategy)`, `branch(checkpoint, strategy, seed)`,
  `run(max)`, `stop`, `diary(hypothesis, observation)`. No shell, no grader, no free text to Bonsai.
- It may not give Bonsai the command, the replacement text, the expected output or what the grader knows.
- Strategies come from `experiments/recovery/registry.json`. Going back restores the sandbox, the tasks and what was read,
  together with the model. Base: `experiments/recovery/live.py`, which already keeps whole jobs and their receipts.
- The wrapper enforces the limits: requests, words, time, attempts, Bonsai's tokens. At most eight attempts a failure.

## Arms, with the same budget

1. Try again with another seed.
2. A fixed rule: the guard for input that was not read, the failure's facts otherwise.
3. A random strategy among those that fit.
4. The guide chooses.

Reported apart: the step repaired, the whole job right, earlier work kept, which strategies were chosen, the guide's time
and cost, and right jobs a minute.

Cases: 6 to 10 known failures from [the development set](recovery-dev.md). The two `verify` jobs are left out, their
question is unclear. Sealed tests stay closed.

## State, 2027-01-01

| part | state |
|---|---|
| `read_file`, `edit_file` | built and tested ([page](meow-file-tools.md)); twelve smoke runs under way |
| `choice_live` in Socrates | built; its checks with the model are still to do ([page](socrates.md)) |
| replay of the file tools | not built |
| the seats | not built |
| limits and cases | to be frozen here before the first guided run |
