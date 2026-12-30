# A run as a sentence

Built after [the brief](gymvm-grammar-brief.md). `sage/sage-observer` reads what a run did as a sentence of a small grammar. **It only watches.** No prompt, choice, tool or task is touched.

## The parts

- `grammars/session.ebnf` (a run) and `grammars/task.ebnf` (one task). Research grammars: leaving them is noted, it is not a mistake of the run.
- `grammar.rs`: file to places and what may follow each (a place for each mention of an event, at most 127, so the state is one 128-bit set). The cursor is copied for a checkpoint.
- `watch.rs`: one cursor for the run, one for each task by its number, and what a grammar cannot say: done twice, unknown task, tasks open at the reply.
- `watch` (program): events in, transitions out (`transitions/1`: the place before and after, what was allowed, the step, flags, hashes of trace and grammars). `experiments/grammar/events.py` makes the events of recorded runs.
- Socrates shows a branch as `path: think, propose, add 1, ...`.

**Events are what the tools and the list told**, not what the model wrote. `add` and `done` come from the list before and after a call. A thought is only `think`. There is no `verify`: nothing in our traces is reliable evidence of a check. Work is not given to a task, since no trace says which.

**After a stray event** the cursor stands at every place that has this event and goes on. An event the grammar does not have is `foreign` and moves nothing.

## The `ebnf` crate (0.1.4, MIT, pinned)

It reads two things differently from how they look, without an error: `a | b c` as `(a | b) c`, and it drops what it cannot read inside brackets. The first turns the brief's own `work` rule into another one. So: `|` beside a sequence needs brackets or is refused, and what the parser understood is written back and compared with the file, sign by sign.

## Old runs through it (`evidence/grammar/`)

516 recorded runs, 3,428 events. Converter and Socrates, written separately, agree on all 432 short runs.

- **No run leaves the session grammar.** 2 of 84 long jobs end in the middle (turn limit). One task is set to done twice.
- **So the grammar does not see failure.** Of 22 long jobs with a wrong result 20 are fault-free sentences: think, call, success, reply. What is wrong is the content of a step or that one is missing, and "success" only means that the command ran.
- **The model has one free step a turn:** after the thought, to call a work tool, a task tool, or to reply (321, 51 and 82 times in the long jobs). All other steps are fixed or told by the tools. If there are transitions to profile, they are at this one place and, after `propose`, in which task tool.
- After a failed command it always tries another (15 of 15), and 10 of those 12 jobs end right.
- `open at reply` is no fault in the short runs: most of these tasks were on the list before and nobody asked for them.

Cost: 31 ns an event against 5 ns without, on ryzen.
