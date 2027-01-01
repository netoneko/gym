# Terminal-Bench 2 with Bonsai 9B: first batch, 2 of 12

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
