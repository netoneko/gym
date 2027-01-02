# Terminal-Bench 2 with Bonsai 9B: 4 of 24 in two batches

## First batch, 2 of 12

1 January 2027. [Plan](plan-tb2.md), written before. Ryzen's GPU, seed 1, one attempt, the task's own time, no limit on turns. Rows, receipts and what the official tests said: `evidence/tb2/batch-1`. Not comparable with the public board.

| Task | | End | s / limit | Turns | Official checks | Steps back |
|---|---|---|---:|---:|---:|---:|
| openssl-selfsigned-cert | **passed** | answered | 413 / 900 | 33 | 6 of 6 | 1 |
| log-summary-date-ranges | **passed** | answered | 741 / 900 | 25 | 2 of 2 | 0 |
| git-leak-recovery | failed | answered | 266 / 900 | 44 | 4 of 5 | 0 |
| constraints-scheduling | failed | answered | 1048 / 1200 | 29 | 2 of 3 | 1 |
| regex-log | failed | answered | 438 / 900 | 17 | 0 of 1 | 1 |
| cobol-modernization | failed | time | 909 / 900 | 74 | 2 of 3 | 0 |
| fix-git | failed | time | 934 / 900 | 80 | 1 of 2 | 3 |
| overfull-hbox | failed | time | 753 / 750 | 70 | 2 of 4 | 0 |
| prove-plus-comm | failed | time | 902 / 900 | 88 | 2 of 4 | 5 |
| vulnerable-secret | failed | time | 906 / 900 | 34 | 0 of 3 | 1 |
| multi-source-data-merger | failed | time | 902 / 900 | 30 | 0 of 3 | 0 |
| sqlite-db-truncate | failed | time | 917 / 900 | 20 | 0 of 1 | 2 |

Expected were 1 to 3.

- **Seven of the ten failures ran out of time**, and about a quarter of all time went into reading the prompt again. This machine writes slowly; the same tasks on the yoga could end otherwise.
- **The three that he handed in and that were wrong** he had called done. `constraints-scheduling`: his own check printed "ALL CONSTRAINTS SATISFIED", and the official one found a meeting that overlaps. `regex-log`: brackets that change what `re.findall` returns, which a run of his own pattern would have shown; that run had failed for want of Python and he let it be. `git-leak-recovery`: the secret was found and the repository was not in the state asked for.
- **A step back was made in seven tasks, and one of them passed.** Without runs where nobody steps in this says nothing for or against the rules. In `prove-plus-comm` five did not help.
- After a step back only he goes back; the machine stays, and a note says so.
- A last command or a last prompt can run a little over the limit (up to 34 s). Nothing that passed did.

## Correction, 2 January
A program that waited for input did not get an end of input, and hung until the limit for one command (180 s), because of a fault in our runner (`serve.py`). In this batch that hit one command: `./vulnerable` in `vulnerable-secret`, which lost 3 of its 15 minutes. That task is run again; the row above stays as it was. In the 63 short tasks it hit one command of `fs4-20`, which passed.

`vulnerable-secret` again, with its full time: failed as before, 902 s, 63 turns, 0 of 3, two steps back, no command hung.

## Second batch, 2 of 12

2 January 2027. Ten medium ones and two hard, otherwise as before. All twelve passed the check before: the official solution passes, the untouched machine does not. The third task hung on the fault above after 14 turns and was started again from nothing; the log of that is kept. Evidence: `evidence/tb2/batch-2`. The receipts of `sanitize-git-repo` are left out and its keys blanked, as they look like real ones.

| Task | | End | s / limit | Turns | Official checks | Steps back |
|---|---|---|---:|---:|---:|---:|
| largest-eigenval | **passed** | answered | 435 / 900 | 21 | 27 of 27 | 0 |
| modernize-scientific-stack | **passed** | answered | 96 / 600 | 8 | 2 of 2 | 0 |
| cancel-async-tasks (hard) | failed | answered | 101 / 900 | 10 | 5 of 6 | 0 |
| query-optimize | failed | answered | 739 / 900 | 38 | 5 of 6 | 1 |
| sanitize-git-repo | failed | answered | 232 / 900 | 25 | 1 of 3 | 0 |
| merge-diff-arc-agi-task | failed | time | 902 / 900 | 85 | 4 of 5 | 0 |
| fix-code-vulnerability (hard) | failed | time | 901 / 900 | 101 | see below | 1 |
| polyglot-c-py | failed | time | 904 / 900 | 35 | 0 of 1 | 4 |
| extract-elf | failed | time | 902 / 900 | 22 | 0 of 2 | 1 |
| db-wal-recovery | failed | time | 927 / 900 | 39 | 0 of 7 | 2 |
| large-scale-text-editing | failed | time | 1204 / 1200 | 71 | 0 of 5 | 3 |
| raman-fitting | failed | time | 904 / 900 | 32 | 0 of 3 | 0 |

- **`db-wal-recovery` was lost at his third command, and the runtime saw it.** The task is to repair a damaged write-ahead log. He opened the database with sqlite3, which threw the log away. The receipts of turns 2 and 3 say that `main.db-wal` and `main.db-shm` changed. He was not told, wondered four turns later where the file was, and searched for its content for 35 turns.
- `query-optimize`: the output is right, the query slower than the limit allows. 1.04 s where 0.80 s are allowed. Other work ran on the machine that evening, so the official tests ran once more later: 1.04 s where 0.81 s are allowed.
- `sanitize-git-repo`: he said that all keys are gone; one was left in another file.
- `fix-code-vulnerability`: no report written, and 85 of 367 tests of the library fail at the end, after his edits with sed.
- `polyglot-c-py`: three turns of 4,096 tokens without a command, 535 of his 900 seconds went into turns without a command.

## Both batches, 4 of 24

One attempt each, chosen by me, 2 of 24 hard where the whole set has 30 of 89. The full set would likely come out lower. Good for comparing our own set-ups, not for the board.

- Time: 74 % writing, 23 % before he writes, mostly reading the prompt. Turns without any command took 10 %.
- The four that passed took 8 to 33 turns. Of the twelve that went beyond 33 none passed. They may be the harder ones.
- He handed in ten and was right in four.
- With a step back 1 of 13 passed, without 3 of 11. Steps back are made where it goes badly, so this does not compare them; they have not rescued much.
