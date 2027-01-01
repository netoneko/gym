# Terminal-Bench 2 with Bonsai: plan, written before the first run

1 January 2027. The real one: [Terminal-Bench 2](https://github.com/harbor-framework/terminal-bench-2) at 2fd12b8, 89 tasks, Apache-2.0. What we called "tbench" or "ordinary terminal tasks" so far (117 of 150) are our own short tasks from NL2Bash and InterCode, not this.

## Setup
| | |
|---|---|
| Model | stock Ternary-Bonsai-2-9B, ryzen's GPU (Vulkan), seed 1, temperature and top-p as in the other Icarus runs (0.7, 0.8) |
| Harness | our runner on Socrates, with Meow's tools: bash, python, write_text, read_file, edit_file, tasks |
| Context | 24,576 tokens, deterministic compaction from 75% to 50% |
| Time | the task's own limit. No limit on turns. A command is stopped after 180 s |
| Kept states | 2 GB |
| Web | on. Hosts are written down, and his commands show the addresses. A run that opens a published solution does not count |
| Grade | the official tests, in the same machine, after he answers or the time is up. He never sees them |

**Only Bonsai goes back, the machine never does.** An agent cannot undo what it did to a computer. After a step back a note says that an earlier attempt was dropped, that nothing it did was undone, and which files below the working folder differ. This is not what the other Icarus runs did: there the work folder went back as well.

**Rules:** version 1's triggers (three times the same, three times the same error, malformed, too long). Steps: before the first of the turns (R2), the same place with words drawn more widely (R4), the start (R0); for a broken turn again (RF), narrower (R3), the start. Left out: R5 needs files put back, R6 and R7 speak of a file put back. Eight at most per kind, after that he goes on alone.

## The machine
The task's own image, unpacked, under one layer that takes all changes; it stays up for the whole run and programs left running go on. Differences from Docker, which can make a task harder or impossible here: one user only (changing owners fails; apt and tar are told so by a setting), no Docker network, only ports 80 and 443 go out. So a task counts only if in this machine **the official solution passes and the untouched machine fails**.

## Order
1. Twelve tasks, one pass, in `experiments/tb2/batch-1`: the four easy ones and eight medium ones without big models, pictures or servers. I chose them by description and size, before he saw any.
2. Then batches of twelve he has not seen. A change is made only between batches and is judged on the next one.

Expected: 1 to 3 of 12. Not comparable with the public board: other runner, one attempt, chosen tasks.
