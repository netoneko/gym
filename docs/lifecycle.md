# A lifecycle automaton over recorded runs

What Kirill's HTO brief asks for before any neural work: an explicit state machine, tested on its own, then run over known trajectories. No model and no training.

- `experiments/tbench/automaton.py`: names each bash call by what can be seen of it (look, read, empty, change, fail, repeat, say) and moves between nine states (start,
  looked, answered, again, changed, checked, failed, stuck, done) with a one-hot transition tensor, `next[k] = sum T[k][i][j] state[i] event[j]`. Run it for its tests.
- `experiments/lifecycle/replay.py`: runs every recorded command again in a fresh sandbox and grades the task after each one. The last verdict equals the recorded one in
  all 452 runs; 79 % of the outputs are the same text (times and md5 of archives are not).
- `experiments/lifecycle/analyse.py`: the numbers below. Action tasks only; time is model time.

## How runs end

| | LFM3, 164 runs | Ministral 3B, 192 runs |
|---|---:|---:|
| solved and kept | 124 | 133 |
| solved, then lost by a later command | 21 | 0 |
| never solved | 19 | 59 |
| time spent on commands after it was first solved | 34 % | 0 % |

The two fail in opposite ways. LFM3 gets there and goes on. Ministral stops after its first result, right or wrong: 36 of its 59 failures end right after a specific output, 14 right
after a command that changed files, without a look at them.

## Could the state say when to stop?

LFM3. "The limit" stops at the moment the grader would pass, which no agent can see. The 12 tasks have been run many times; the 34 are newer and more varied.

| stop | 12 tasks, solved of 96 | an hour | 34 tasks, solved of 68 | an hour |
|---|---:|---:|---:|---:|
| as recorded | 71 | 208 | 53 | 116 |
| the limit | 83 | 354 | 62 | 227 |
| at the first specific output, or after checking a change | 72 | 476 | 44 | 221 |
| when a command gives the same result again | 76 | 247 | 51 | 135 |
| only after checking a change | 70 | 214 | 55 | 142 |

- **A perfect sense of "done" would nearly double LFM3's verified tasks an hour** and add 9 to 12 passes in each set.
- **Changed, then checked, is the one state worth trusting**: solved 92 % of the time on the 34 tasks. Stopping there gives 22 % more an hour on them and nothing on the 12, where
  few tasks change files.
- **"It printed something specific" is not enough**: solved 56 % of the time on the 34 tasks. The rule looks excellent on the 12 tasks and loses nine passes on the 34.
- The automaton sees that something happened, not whether it answers the request. That is what is missing for tasks that only print.

Read it with care: seven rules were tried on the same recordings, the runs repeat few tasks, and a stopped run is computed, not run.

## Live: stop once a change has been checked

`MEOW_STOP_CHECKED=1` (harness: `TBENCH_STOP_CHECKED=1`, off by default). When the state is "checked", the next request goes out with `tool_choice: none`, so the model can only
close. LFM3 on the yoga's 840M, 2026-12-28, the 18 tasks where a recorded run ever changed files, three rounds each way in the order off, on, on, off, off, on.

| | off | on |
|---|---:|---:|
| passed | 48/54 | 45/54 |
| commands a task | 5.9 | 3.4 |
| tokens a task | 2433 | 1174 |
| seconds a task | 27.5 | 13.7 |
| verified tasks an hour | 117 | 219 |

- It fired in 41 of 54 runs. The three passes fewer are within what the same tasks vary by from round to round, so a small loss is not ruled out.
- Of the nine failures with it on, six had finished and got the task wrong. Three were cut off while the model wanted another command; two of those commands would have changed files again
  (`rm -rf` on the directory it had just found left over, and a copy done once more), one only looked.
- In 20 of the 41 the closing reply is a tool call written out as text, not an answer. That is harmless to a grader and no good to a person.
- Next: let the model write its call, run it if it would change files, and stop if it would only look. The automaton already tells the two apart.
- These tasks were picked because they change files. Over all tasks the gain is smaller.

### Second version: only a command that would change files

`MEOW_STOP_CHECKED=2`: after the check the model may write another command. It runs if it would change files; if it would only look, the task ends there. Same 18 tasks, two rounds each, order
off, 2, 1, 1, 2, off, all with a 30 s limit on commands.

| | off | 1: no more commands | 2: changes only |
|---|---:|---:|---:|
| passed | 31/36 | 33/36 | 33/36 |
| seconds a task | 23.0 | 12.0 | 12.7 |
| verified tasks an hour | 135 | 274 | 260 |

Over both tests version 1 passed 78 of 90 and no rule 79 of 90: the earlier loss of three was chance. Version 2 is no better by these numbers; it is preferred because it lets
the model repair what it has just found, and never makes it write a command as its closing words.

## Handing over from Ministral to LFM3, computed

From the replayed recordings of the 12 tasks both models ran (each task weighs the same; an LFM3 run costs its mean on that task; reading the prompt again is not counted).

| | passed | seconds a task | verified an hour |
|---|---:|---:|---:|
| Ministral alone | 69 % | 2.0 | 1247 |
| LFM3 alone | 74 % | 12.8 | 208 |
| hand over when it ends failed, stuck, going on, or without a reply | 72 % | 3.0 | 882 |
| and when it ends on an unchecked change | 79 % | 5.0 | 565 |
| a perfect detector: the limit | 90 % | 6.8 | 479 |

What can be seen from outside finds 12 of the 31 points Ministral loses. The other 19 are printed answers that look fine. `experiments/lifecycle/second.py` tests ways to ask again.

A deadline for LFM3 (cut the run at T seconds of model time, keep the files as they are): 10 s passes 66 % at 324 an hour, 45 s passes 76 % at 176, none passes 76 % at 156.

## Ministral on all 50 tasks, and a forced look

2026-12-28, 50 regular tasks, four rounds each way in the order off, on, on, off, off, on, on, off. `MEOW_VERIFY=1` sends a model that wants to finish right after changing files back once, with a
command required.

| | off | on |
|---|---:|---:|
| passed | 113/200 | 111/200 |
| seconds a task | 2.9 | 7.7 |
| verified tasks an hour | 711 | 259 |

- The forced look does not help. It fired 44 times. Told only that it has to run something, the model may look, but also runs `echo 'Done.'` or deletes its own result.
- On the 12 familiar tasks Ministral passes 34 of 48, on the other 38 only 79 of 152. The rates computed from the 12 tasks alone flatter it.

## A second opinion on a printed answer

`second.py` on the 53 of 100 runs (two of the rounds without the forced look) that ended on a printed answer, 31 right and 22 wrong. The answer counts as doubted when the second output differs.

| second opinion | wrong answers caught | right answers doubted | seconds |
|---|---:|---:|---:|
| the same request again, fresh | 17/22 | **2/31** | 0.6 |
| "someone ran this; use a different command" | 17/22 | 18/31 | 0.7 |
| "use a less common command" | 18/22 | 19/31 | 0.8 |
| "is this right, yes or no" | 16/22 | 14/31 | 0.4 |

Asking again, with nothing added, is by far the best: a wrong answer seldom comes out the same twice. Asked for another way, the model does worse and spoils the comparison.

## The strategy, computed on 50 tasks

LFM3 starts afresh on a task handed over; its pass rate and time on each task are its recorded ones (with the second stop rule on the 18 tasks that have it).

| | passed | seconds a task | verified an hour | handed over |
|---|---:|---:|---:|---:|
| Ministral alone | 53 % | 2.6 | 742 | |
| LFM3 alone | 83 % | 14.9 | 201 | |
| visible trouble, or an unchecked change | 72 % | 8.4 | 308 | 44 % |
| and the same request again disagrees | 84 % | 13.8 | 218 | 63 % |
| a perfect detector | 92 % | 12.7 | 259 | 47 % |

With both checks the pair is about as good as LFM3 alone: one point and 8 % more tasks an hour, well inside the noise. Even a perfect detector gains nine points and 29 %. The gain depends on tasks
Ministral does well. Computed, not run.

## A time limit on commands, and a prompt that says when to stop

Same day, 53 tasks, old prompt against `experiments/tbench/system-stop.txt` with `MEOW_TOOL_TIMEOUT=30`, order old, new, new, old; then the limit alone on the three slow tasks, four times.

| tasks | old: passed | new: passed | old: an hour | new: an hour |
|---|---:|---:|---:|---:|
| first 16 | 28/32 | 25/32 | 415 | 353 |
| 34 newer | 52/68 | 55/68 | 120 | 119 |
| 3 slow | 6/6 | 6/6 | 41 | 88 |
| 3 slow, limit alone | | 12/12 | | 79 |

The limit is worth having: 88 s to 46 s a slow task by itself. The prompt made no clear difference: 80 of 100 regular tasks each way.
