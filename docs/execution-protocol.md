# An explicit end, and stopping a turn that does nothing

2 January 2027, ryzen, first block (04:00 to 05:58). [Plan](plan-execution-protocol.md), frozen before. Evidence: `evidence/execution-protocol`. The 22 short tasks were picked because one or both models had failed most of them, so these are no success rates. One seed.

**Is `done` a reliable end? For Bonsai mostly, for LFM3 not at all. It makes no answer better.**

| 22 tasks | Bonsai, as before | Bonsai, `done` | LFM3, as before | LFM3, `done` |
|---|---:|---:|---:|---:|
| Right when read, without model and arm in sight | 13 | 13 | 9 | 10 |
| **Right and handed in** | **13** | **10** | **9** | **0** |
| Old grade, however it ended | 10 | 10 | 7 | 9 |
| Ended with `done` | | 15 | | **0** |
| of these at once | | 8 | | 0 |
| Seconds, all | 1,187 | 1,106 | 355 | 774 |
| of these for replies that were dropped | | 212 | | 192 |

Against the old way, right when read: Bonsai two saved (fs1-58, nl-7139) and two spoiled (fs1-15, nl-5002); LFM3 three (fs1-29, fs4-20, nl-11650) and two (nl-7139, nl-8584). That is what another draw of the same model looks like.

## Ending

- **A new seed does not help** a reply without a tool. LFM3 wrote the same sentence again, nearly word for word, until the tries were used up. The tool was in his prompt (74 tokens longer); 0 calls in 45 runs.
- **Saying why helps Bonsai** (arm DN, the 14 tasks where D had dropped a reply): 11 end with `done`; with the 8 that did at once, 19 of 22. In D it is 15. For LFM3 it changes nothing, 0 of 22.
- So requiring `done` throws right work away: three of Bonsai's results, all ten of LFM3's. **Take `done` where it comes, and words without a tool as an end as before.**
- No turn was refused for a wrong mixture of calls. One call of Bonsai's could not be read; he went on from there and ended.

## Early stop

**It never fired where it was tried.** `polyglot-c-py` had three turns of 4,096 tokens in its older run; this time it had none, in both arms. Both ran out of their 900 s (71 and 64 turns), both failed. `modernize-scientific-stack`, which he had solved before, was solved in both (190 and 100 s; the difference is one dropped reply and chance). Bonsai's short tasks have no turn of 1,024 tokens.

**In recorded turns** (`offline.py`; where a call begins is estimated from its share of letters):

| Stop at | Bonsai, 1,725 turns: cut | still useful without the cut | LFM3, 1,084 turns: cut | still useful |
|---|---:|---:|---:|---:|
| 512 | 17 | 6 | 43 | 41 |
| **1,024** | **8** | **0** | 14 | 12 |
| 2,048 | 7 | 0 | **2** | **0** |

For Bonsai 1,024 would have saved 975 s of writing, all of it in Terminal-Bench. LFM3 thinks longer and then still calls: for him 2,048. "Useful" means that it ended in a call or an answer, not that it was right. What he does after the stop is not measured.

## Not done

W2 (33 turns) and `error(reason)`: [second block](execution-protocol-2.md). `sqlite-db-truncate`: no time. DW1 on LFM3's short tasks ran for one task only (fs4-24) and did not fire. The controls nl-2685, nl-7800, fs1-31 and fs4-8 stayed right for both models in every arm that ran them, though not always handed in.

Departures: DN was added after the first trials and before the freeze. The long control started after the cutoff in the script, by hand, and ended inside the two hours.

## My guess, before

Nothing better: right. Bonsai ends with `done` in 14 to 18 of 22: right, 15. LFM3 in fewer than 5: right, 0. DN brings most to an end: only Bonsai. The early stop saves minutes in `polyglot-c-py`: not tested, it had nothing to stop.
