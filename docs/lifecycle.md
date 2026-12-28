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

## A time limit on commands, and a prompt that says when to stop

Same day, 53 tasks, old prompt against `experiments/tbench/system-stop.txt` with `MEOW_TOOL_TIMEOUT=30`, order old, new, new, old; then the limit alone on the three slow tasks, four times.

| tasks | old: passed | new: passed | old: an hour | new: an hour |
|---|---:|---:|---:|---:|
| first 16 | 28/32 | 25/32 | 415 | 353 |
| 34 newer | 52/68 | 55/68 | 120 | 119 |
| 3 slow | 6/6 | 6/6 | 41 | 88 |
| 3 slow, limit alone | | 12/12 | | 79 |

The limit is worth having: 88 s to 46 s a slow task by itself. The prompt made no clear difference: 80 of 100 regular tasks each way.
