# Pilot: can failures be prevented? (1 January 2027)

Plan: [plan-prevent.md](plan-prevent.md). Ten jobs, two seeds, four arms, on ryzen: 80 rows, 46 of them new runs (the others are copies, because the guard would have held nothing), 3.0 hours. Receipts checked: no faults. Rows: `evidence/recovery/prevent-pilot.jsonl`; table: `experiments/recovery/prevent_table.py`.

**A pilot of ten jobs proves nothing.** It was there to see whether the arms work. Four of the jobs (`probe`) were chosen because an input had been destroyed in them before, so they favour the guard.

## Result

| Arm | Jobs wholly right | Parts right | Runs with harm to a given file | Hit the 60 turns | Cost |
|---|---:|---:|---:|---:|---:|
| A sentences | 9 / 20 | 75 / 166 | 6 | 0 | 88,795 |
| B contract | 6 / 20 | 96 / 166 | 0 | 6 | 110,763 |
| C sentences + guard | 11 / 20 | 113 / 166 | 0 | 2 | 97,552 |
| D contract + guard | 6 / 20 | 96 / 166 | 0 | 6 | 110,763 |

| | Wholly right | 95 %, jobs resampled |
|---|---:|---|
| B - A | -0.15 | -0.50 to 0.20 |
| C - A | +0.10 | 0.00 to 0.25 |
| D - B | 0.00 | the guard never acted |

Only on the six new jobs (`dev2`): A 6, B 3, C 6, D 3 of 12. There the guard added parts (62 against 57 of 94) and no whole job.

- **The guard** acted once in each of the six runs where A did harm. Two of the six became wholly right, two partly right (9 of 12 and 5 of 12 parts), two stayed at nothing.
- **The contract** had no harm in 20 runs, so D is B in every row. It brought more parts right than A and fewer whole jobs, at 25 % more cost.

## What the failures look like

**1. A command that was thrown away: our fault.** In two runs of A (`probe-flow-3` and `dev2-select-1`, seed 1) Bonsai wrote a complete command, but inside his thinking, without closing it first. Socrates takes a turn that ends like this for the final answer, so the run ended at the first turn with nothing done. It is not Bonsai giving up. Both runs are in A, and C copies them, so **A and C are scored too low by up to two jobs each**. `lost_calls.py` finds the same in one earlier recovery run on ryzen (`dev-r`) and in two runs of the extra seed on the yoga.

**2. The same command again and again.** Command and output both equal to an earlier pair in the same run: 43 times in the 20 runs of A, 152 times in the 20 of B. At least five such repeats: 3 runs of A, 8 of B; one of each still ended right. In `probe-flow-3` seed 2, B has four parts right and then writes "Let me try a completely different approach" and sends the command it has already sent, 37 times in all. In `dev2-pairs-1` seed 1 it reads the same files round and round until the context is full, and never writes.

Why B loops more is not known. It may be the list, the words or chance: most of the difference comes from a few runs.

**3. Hidden errors.** In `dev2-pairs-1` seed 2 B's `awk` program looks things up in a list that it never fills, and ends with `2>/dev/null || true`. Empty output, status 0. Bonsai concludes that `<(cat file)` does not work here. It does; this was tried in the sandbox.

**4. Finished and not stopping** was my worry after the first run. It is not a problem: in all 17 runs that got everything right he stopped 2 to 8 turns later.

## Before `confirm`

1. Accept a complete command that was written inside the thinking. This is a repair of the runtime and goes into all arms.
2. D can be left out of the cost: with the contract the guard had nothing to do. It stays in the plan, since a row that equals B costs nothing.
3. Repeats are the largest thing left that a runtime can see by itself. That is an intervention, so it belongs in Experiment 2, not here.

`confirm` has not been run.
