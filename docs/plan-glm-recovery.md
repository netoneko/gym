# Plan: GLM debugs failures she was not chosen for

2 January 2027, ryzen's GPU (Vulkan). After Kirill's brief ([gym-glm-recovery-followup](briefs/gym-glm-recovery-followup.md)). Frozen before GLM read any of these runs. Code: `experiments/glm-recovery`. Runs end as in [worker-protocol](worker-protocol.md).

**Question.** In [glm-debug](glm-debug.md) one sentence of hers took restarts from 19 to 53 right of 81. Does that hold on other failures, against a note that says nothing in the same place, and with right runs among them?

## Cases

The plain runs of [rules](rules.md), by the labels read there by hand: all 27 failures of LFM3 and all 15 of Bonsai, 10 tasks among them failed by both. 42 cases, 32 tasks. None is a fault of the machine. With them 8 right runs of each model, drawn by chance. 58 in all, `pick.py`, seed 7. Block 1: 8 tasks both failed, 4 other failures of each, 4 right ones of each (32). Block 2: the rest (26).

These runs were made on the yoga and read by me before, so they are fresh for GLM and not for me. nl-783, nl-4868 and nl-11540 were also used to try out the reviewer of the [semantic interventions](plan-semantic-intervention.md).

## First step: she reads

`glm-5.3`, low effort, 0.6, 60 s, 2,048 tokens an answer, up to 4 looks into throwaway copies of the machine before and after. She sees the request, calls and outputs, what changed, the answer. Not his thoughts, no grade, no reference, no label, and not how many are wrong. She says correct, incorrect, incomplete or uncertain, the first turn that rests on the mistake, its kind, what shows it, how sure she is, and one general instruction. Filter as in the semantic interventions; two more tries at the wording, then there is no instruction. No answer in time: abstained, and not asked again.

## Second step: he tries again

Where she names a turn and has an instruction that may be used, right runs that she calls wrong included. Seeds 101, 102, 103, 150 s each, 0.7 / 0.8, 24,576. Every try in its own machine, brought there by running the recorded calls again; results that come out differently are counted.

| Arm | |
|---|---|
| P | From before that turn: "Note from the runtime: work on the request above." |
| G | The same place and seed: "Note from the runtime:" and her instruction. |
| F | From the end, nothing put back, her instruction as a message, and "go over the result again". |

P has a note this time; in glm-debug the tries alone had none. P and G run first, block by block, then F for all the same cases. The first 60 task runs of the semantic interventions have been looked at in total: there the blank note did as well as her sentence, in 8 places. That is why P has one.

**Another machine than the recorded runs:** ryzen, not yoga. Same model files, same runner, other card. It is the same for P, G and F.

## Counted

Right when read by hand, model, arm, seed and her finding hidden; the old grade beside it. G against P by case, not by seed: three seeds of a case are not three cases. Cases where G has more right than P, fewer, the same; exact sign test over cases; an interval for the difference by drawing cases again. F against G the same way. Her: failures found, right ones called wrong, abstentions, first turn and kind by model. Seconds and tokens, hers and the original run's too, and seconds per repaired case. Cases never right. Instructions that give the method or the answer away, read by hand, and the result without them. Failures she calls correct stay in the count as not repaired.

Nobody reads her findings or a grade before the tries are read.

## Later, with plans of their own

The same on the failures of arm A of the semantic interventions, once those are read. And the longer jobs: does GLM see that the work is done while he goes on. She only watches there; nothing is stopped.

**My guess (Claude).** She calls 36 of 42 failures wrong, and 2 of 16 right ones. P is right in 30 % of the tries, G in 50 %, F in 45 %. Smaller than last time because of the note in P. Most mistakes again in turn 1.

## Changed while it ran (2 January, 14:02)

In nl-8529 a file may be read by its group and not by its owner. Inside the machine that does not matter, as he is root; my copying stood outside and failed, for both models. Found after 17 of 58 readings, before any try. `run.py` now opens such a file for a moment and puts its mode back; tested. The 17 findings are kept, unread; two readings that were under way began again. Nothing else changed.

## Cut short (2 January, decided with Kirill after the preliminary numbers)

The run ends after block 1 of P and G, both models. Block 2 and all of F are dropped. Reason: what is useful for the local models, where they go wrong and how early, is in the finished readings; the rest mostly asks how good GLM's instructions are. Decided after seeing totals of 15 cases by the old grade (blank note 10, her instruction 14 of 45), so the smaller sample is not one that was planned. Tries of block 2 that began before the stop are not counted.

**Stopped, 15:28.** Kirill needed the ryzen for the next experiment. 147 of 150 tries of block 1 are there; the last case, Bonsai on nl-783, has two of three with the blank note and one of three with hers.
