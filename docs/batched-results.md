# All the results of a turn go back together (1 January 2027)

**The fault.** A model may ask for several tools in one turn. Meow ran all of them, and then sent the model a request after the *first* result. The model saw one answer out of three, asked for the
missing ones again, and from then on every answer it got belonged to an older call (one to five turns, in one run up to twelve), until the end of the session. In one `meeting` run he typed `cat bo.csv`, was shown `slots.csv`, and
concluded "the CSV files all have the same data", "the files have been modified", "something weird going on with the environment". He read what he was shown correctly.

**The fix.** `Meow.tick` takes every waiting result of the turn and sends them in one request. If the request fails, all of them are put back in order. `test_memory_loop.py` plays turns with three calls and
refused requests and checks that each request has all the results of its last turn; the old `meow.py` fails it. The same fix and a test are in the meow.py repository, branch `file-tools`.

**How much it touched** (counted in the logs: a result is late when the model has made other calls since the one it answers):

| Runs | with late results | late results |
|---|---|---|
| Errands, five rounds (`evidence/errands/collect`) | 9 of 54 | 287 of 1,605 |
| File tools, smoke (`file-tools-smoke.jsonl`) | 7 of 12 | 174 of 247 |
| Compaction at 24K, arm I, stopped on finding this | 2 of 6 | 9 of 38 |
| Ministral, netbsd and youtube | 2 of 6 | 24 of 68 |
| oof box (all 26), malice mizer, netbsd with Bonsai, SWE | 0 | 0 |

In the errands it is every `inventory` run, three of four `reservations`, one `dispatch` and one `elapsed`; six of the nine still ended right. So the repeated calls counted in those runs are partly ours, and the
smoke's comparison of Meow with and without file tools is void: `meeting`, `dispatch`, `inventory` and `reservations` had late results in at least one arm. The recovery and prevention studies ran on Socrates,
which takes all answers of a turn at once, and are not affected.

**Consequence.** Arm I is run again from the start with the fix (`r2`). Old runs are kept and marked here, not repaired.

## Arm I with the fix (24K, no compaction, seed 1)

| Errand | Before the fix, same tools and seed | With the fix, yoga |
|---|---|---|
| preferences | right, 25 s, 6 requests (yoga) | right, 25 s, 6 |
| inventory | right, 53 s, 10 (yoga) | right, 36 s, 4 |
| elapsed | right, 68 s, 12 (yoga) | right, 68 s, 12 |
| meeting | right, cut off at 600 s, 48 (ryzen) | **wrong**, 328 s, 22 |
| dispatch | right, 298 s, 48 (ryzen, partly beside other work) | right, 49 s, 9 |
| reservations | right, 117 s, 13 (ryzen) | right, 111 s, 6 |

No late results. Five of six right, against six of six before: fewer wasted turns, and nothing that shows more right answers. One seed. Highest context 15,767 tokens (`meeting`), so compaction, which begins at 18,432 with
24K, would not have run in any of them.

## What `meeting` looks like without the fault

Six runs have no late results: five from the errands, one from the smoke. (`slots.csv` must hold five windows.)

| Run | Right file seen at request | Requests in all | Errors after that | Result |
|---|---|---|---|---|
| r01 | 7 | 22 | 8 | right, cut off at 600 s |
| r02 | 29 | 30 | 0 | right |
| r03 | 8 | 23 | 2 | right |
| r04 | 14 | 15 | 0 | right |
| r05 | never | 19 | - | wrong |
| smoke, meow | 9 | 44 | 16 | right, cut off at 600 s |

1. **Before the file is right:** his own script breaks on types (pairs, minutes, `datetime`), and he repairs it by writing the whole script again.
2. **After the file is right (three of five):** he writes a program to check the file, the program is broken, and he debugs the checker until time is up. In the smoke run the same `TypeError` came 15 times.
   The file was right all along.

**Arm I's `meeting` went wrong in a third way.** His program lists the free minutes and takes the last one as the end, so every window ends a minute early (09:20 to 09:44 instead of 09:45). All five windows were found.
His own check then said "24 minutes", which was the clue. He did not ask why the end is 09:44 when Bo's file says 09:45; he threw out the two windows that were now "too short" and looked at the file seven more times.
So the check found the mistake and he repaired the wrong thing.

