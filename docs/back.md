# How far back must one go to repair a decision? (31 December)

Plan, frozen before: [plan-back.md](plan-back.md). Seven failed runs, 50 places, 8 seeds each, 400 tries on ryzen, nothing forced. Three tries made twice gave the same words. That does not hold for 29 others: Bonsai ran `ls -la` or the like there, which shows the time of day, and another time gives other words. **Exploratory: runs chosen because they failed.** Right means the first write of the file is right, not that the whole job is.

| Went back to | Right |
|---|---:|
| half the command written | **0 of 56** |
| the call begins | 11 of 56 |
| the thought closes | 8 of 48 |
| 3/4 of the thought | 15 of 56 |
| 1/2 | **21 of 56** |
| 1/4 | 20 of 56 |
| the turn's start | 16 of 56 |
| the start of the turn before (two runs) | 8 of 16 |

**The comparison fixed before: start of the turn minus begin of the call, +9 points [-4, +21]. Not decided.** That the middle of the thought is best was seen afterwards.

- **With half the command written nothing was repaired**, in any run.
- **The end of the thought is no better than the begin of the call**: 8 and 7 right in the six runs that have both, 12 of these 15 in `chain-5`. There the plan is mostly made.
- **The runs differ more than the places.** `chain-9` 0 of 56, `chain-11` 1 of 56; `chain-5` 47 of 56 from any place before the half command, so its failure was mostly bad luck.
- **The guess was half wrong**: under 10% was expected at the begin of the call, it is 20%. 20 to 40% at the start: 29%. `chain-9` under 20%: yes.

**Ranked rewind, on paper** (`rank.py`, thought of after the outcomes were known). Places ranked by the other six runs, then the chance that at least one of 4 tries is right, mean of the seven: all 4 from the best place 65%, all 4 from the turn's start 59%, one from each of the four best 56%, all 4 from the call 36%. With seven runs 65 and 59 are not apart. The ranking is nearly the same every time, so a fixed order may do. **All this counts a rescue if any of the 4 is right; a runtime has no judge to say which.** That is the open part: [plan-trace.md](plan-trace.md).

Tables `evidence/back/ryzen.txt`, `ranked.txt`; every try with its words, commands and outputs `evidence/back/tries.jsonl.xz`.
