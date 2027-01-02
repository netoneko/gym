# Plan: GLM debugs the failed short tasks

2 January 2027, yoga, written before the runs. Kirill's question: put the failed tasks through GLM as the debugger, maybe we learn something. Code: `experiments/glmdebug/case.py`.

**Cases.** The 18 tasks of the [protocol battery](plan-execution-protocol.md) that one or both models got wrong, as both models ran them on the yoga with seed 1: 36 recorded runs, 26 wrong and 10 right by my reading. GLM is not told which, nor that there are more wrong ones.

**First step, GLM alone.** She reads the request and the run, and may run up to six commands in throwaway copies of the machine at any turn. She names the first turn that rests on the mistake, its kind (from a list of eleven, "nothing is wrong" among them), the cause, whether he had what he needed in front of him, and one general rule. She does not see the grade, my reading or the reference.

**She cannot give the answer away** as she did in the stabilization runs: the worker gets only the rule, and a rule with a number, quote, path, option, file name of the task or program name is refused before it is used. What gets past that I read by hand.

**Second step, the worker.** From before the turn she named, in a new machine brought there by running the recorded calls again: three seeds plainly, the same three with her rule behind the last message. 150 s each, 0.7 / 0.8, the old way of finishing. What the recorded calls print again may differ in order; that is counted.

**Counted.** Her: wrong ones found, right ones left alone. The restarts: right out of three, plain against rule, by the old grade and read by hand without the arm in sight. Plain restarts that come out right say it was chance; those that never do, a habit. The rule helping says he could do it and was not thinking of it; the rule not helping, that he cannot, or that the finding is wrong.

**Different from the recorded runs:** reading files for the memory no longer counts as an access (nl-10395 asks for access times; our own runner had made that one unfair).

**Limits.** Cases chosen by outcome. Three seeds. One supervisor. A rule written for one failure and tested on the same one is not yet a rule: whatever helps has to be tried on fresh tasks.

**Seen before the freeze:** GLM on two Bonsai cases. She left nl-5002 alone (right) and found `food` in nl-7813. Both are run again.

**My guess (Claude):** she finds 21 to 24 of 26 and is wrong about 1 of 10. Plain restarts are right in a quarter of the tries, with the rule in half for Bonsai and a third for LFM3.
