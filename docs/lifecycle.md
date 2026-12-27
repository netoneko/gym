# A lifecycle automaton over recorded runs

What Kirill's HTO brief asks for before any neural work: an explicit state machine, tested on its own, then run over known trajectories. No model and no training.

- `experiments/lifecycle/automaton.py`: names each bash call by what can be seen of it (look, read, empty, change, fail, repeat, say) and moves between nine states (start,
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
