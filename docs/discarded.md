# What we tried and let go (up to 1 January 2027)

Ideas that did not work, were dropped, or were never properly tested, with the reason. The point is not to try them again by accident, and to see which were really answered.

**How to read the verdict:**

- **No**: tested as planned, and it brought nothing or did harm *in that setting*.
- **No lead**: a small or exploratory test without a visible gain. Could be wrong.
- **Void**: the test was broken. The question is open.
- **Dropped**: a decision, not a measurement.

"Not found" is not "not there". Almost everything here is one model (stock Ternary-Bonsai-2-9B), short file jobs and few seeds.

## 1. Telling him something

| Idea | Verdict | What happened | Source |
|---|---|---|---|
| A sentence in the system text: work carefully, look after each step, say first what should come out | **No** | 168 runs: 75 to 77% of parts right whichever sentence, 20% slower. Mostly the sentence was not followed. An effect of up to 13 points is not ruled out | [look](look.md) |
| Repeat the request after every command | **No lead** | 31 of 48 against 33 for stock | [task-memory](task-memory.md) |
| One line that says "that gave the same output as before" | **No lead** | 32 of 48, and 10 early stops against 3 | [task-memory](task-memory.md) |
| A review before he may stop | **No** | 45 reviews, no file changed: 0 of 8 wrong stops saved, 0 of 37 right ones spoiled | [sage-jit](sage-jit.md) |
| Force a command after a change (Ministral) | **No** | 111 of 200 against 113, more than twice the time. It ran `echo 'Done.'`, or deleted its own result | [lifecycle](lifecycle.md) |
| A prompt that says when to stop (LFM3) | **No lead** | 80 of 100 either way | [lifecycle](lifecycle.md) |
| Write the jobs as a contract, to prevent failures | **No** | 19 of 54 jobs, the same as plain sentences | [confirm](confirm.md) |
| Forced words when going back | **No lead** | 2 of 23 changed tries right, and the words that worked told him the answer | [preliminary](preliminary-20261231.md), [alongside](alongside.md) |

**What remains:** facts did better than advice in one planned comparison (ledger against a reminder of the same length, +15 points, 0 to +31), but nearly all of it came from one template.

## 2. Lists and task tools

| Idea | Verdict | What happened | Source |
|---|---|---|---|
| A task list makes short shell work better | **No** | 276 runs: a list given, a list he makes, and the parts said twice in plain text all give 89%. Up to 20 small parts; longer work is open | [lists](lists.md) |
| His ticks tell the runtime what is done | **No** | 17% of the parts marked done were wrong, and 271 right ones were still open | [lists](lists.md) |
| A neuron reader that announces "he will make a list" | **No** | It hears it two or three words before the end of the thought. A search for the word "checklist" sees it earlier | [profiler](profiler.md) § 11 |
| A list gets lost at one word; mend that word ("..., then") | **Dropped** | True in one job of four (26 of 48 against 1 of 48). The others do not hang on a word, so the planned test was not run | [profiler](profiler.md) § 8, [plan](plan-finish-the-sentence.md) |
| "Also," or "Finally," brings the list back | **No lead** | He speaks of a list, and his first act stays bash | [profiler](profiler.md) § 10 |

## 3. Reading and pushing neurons

| Idea | Verdict | What happened | Source |
|---|---|---|---|
| Neurons that know whether stopping is *right* | **No lead** | No better than shuffled labels; only 11 wrong stops to learn from. Neurons for *that* he stops exist | [neuron-map](neuron-map.md) |
| The state corrects him where he is wrong | **No** | It shows what he believes. Where he is wrong it is mostly a coin | [signal-recheck](signal-recheck.md) |
| The layers foretell that a try will fail | **No** | 0.69 against 0.72 for counting how often he looked. With equal looks nothing is left | [trace](trace.md) |
| Foretell a wasted repeat | **No** | 0.69 to 0.70 from the state, 0.72 from the log | [errands-collected](errands-collected.md) |
| Being unsure foretells a mistake | **No** | 0.41: if anything the other way round | [trace](trace.md) |
| Push "call a tool again" into layer 15 | **No** | The margin moves, no choice changes beyond what random directions do | [bonsai-tool-activations](bonsai-tool-activations.md) |
| Steer a 0.8B Qwen to act or not to act | **No lead** | One more file found, on 16 prompts with one try each | [results](results.md) |

**The rule that came out of it:** a reader must beat the text and the log before it is worth its cost. So far only "about to stop" does, and that has no use of its own yet.

## 4. Going back and trying again

| Idea | Verdict | What happened | Source |
|---|---|---|---|
| Go back into the command, or to the end of the thought | **No** | Half the command written: 0 of 56. End of the thought: no better than the begin of the call | [back](back.md) |
| Another temperature after going back | **No lead** | Cold -3 points, hot -4, wide +2 over 112 tries each. Cold in the later recovery test: 7 of 31 against 10 for stock | [warm](warm.md), [recovery-dev](recovery-dev.md) |
| Start the whole job over | **No** as a first choice | Works about as often as going back one turn, at more than twice the cost | [recovery-dev](recovery-dev.md) |
| One repair for all failures | **No** | Being told what failed repairs 10 of 20 wrong outputs and 0 of 8 unread inputs. The guard does 5 of those 8 | [recovery-dev](recovery-dev.md) |
| The input guard brings more right answers | **No** | Acted once in 54, and that job's parts were right without it too. It costs nothing and stays as protection for files | [confirm](confirm.md) |
| GLM finds the way back better than chance | **No lead**, stopped early | 2 rescues against 3 by chance on five runs, in 34 minutes against 19 | [preliminary](preliminary-20261231.md) |
| A rule that catches a repeated call (`catch`) | **No lead** for repeats | The one time it caught a repeat in that test, the job still failed. Its rule for missing files helped (45 of 48 against 38), on tasks written around it | [task-memory](task-memory.md) |

**And some failures go nowhere:** in `chain-9` he sees the right numbers and writes the same kind of wrong command in every try that we made. Luck, place and temperature do not help when the wrong command is what he means.

## 5. Memory and context

| Idea | Verdict | What happened | Source |
|---|---|---|---|
| The model's own summary is the best memory | **No** | Loses about 40% of the facts at the first go and takes about 41 s. A list written without a model kept as much, for nothing | [compaction-study](compaction-study.md) |
| Notes under headings, rewritten each time | **No** | Once they collapsed from 7 right answers to 1. They also claimed fixes that never happened | [compaction-study](compaction-study.md) |
| The Oof reviews tell memories apart | **Void** as a test | Too hard: 10 of 18 runs wrote no report. Remembering nothing did not do clearly worse | [oof-memory](oof-memory.md) |
| Dask from SWE-EVO as a test of memory | **Dropped** | 0 of 8 requirements. It would measure coding | [compaction-study](compaction-study.md) |
| LOCA tasks at 16K or 24K | **No** | 0 right of 24. Context fills, and one tool answer can be 7,000 tokens. A short tool list makes the start six times faster and no run right | [loca-pilot](loca-pilot.md), [loca-list](loca-list.md) |
| A summarizer by TF-IDF or by attention | **Dropped** before building | Collect data first | |
| 12K context | **Dropped** | 16K later | [plan](plan-deterministic-compaction.md) |

## 6. Thinking more, and asking somebody else

| Idea | Verdict | What happened | Source |
|---|---|---|---|
| More thinking, LFM3 | **No** | 96 tokens a reply passes as many tasks as no limit, with 83% more an hour | [thinking-limit](thinking-limit.md) |
| More thinking, Bonsai (64 or 128 instead of 32) | **No lead** | 31 of 48 each against 33, with more early stops | [task-memory](task-memory.md) |
| Thinking limits by state | **No** | Nothing over one number | [thinking-limit](thinking-limit.md) |
| LFM3 judges Ministral's answers | **No** | Yes or no: caught 1 of 31 failures. With thinking: 3 of 31, and refused 10 of 97 good ones | [ministral-first](ministral-first.md) |
| "Use another command" as a second opinion | **No** | Doubts 18 of 31 right answers. The same request again doubts 2 | [lifecycle](lifecycle.md) |
| Ministral first, LFM3 on failure | **Dropped** | Computed, not run: about as good as LFM3 alone | [lifecycle](lifecycle.md) |

## 7. Tools and harnesses

| Idea | Verdict | What happened | Source |
|---|---|---|---|
| Python as the only tool | **No** | Weakest set for Ministral on ordinary tasks. Mending its imports did not help (69 against 78 without) | [tool-combinations](tool-combinations.md) |
| A text writer for ordinary tasks (Bonsai) | **No** | 117 of 150 with and without. It does help where exact text matters | [tool-combinations](tool-combinations.md) |
| Show him the file he just wrote, in the receipt | **No lead**, stopped early | Far fewer `cat`s, no time saved | [preliminary](preliminary-20261231.md) |
| Read both possible receipts while the command runs | **Dropped** | A command takes 0.016 s, so there is at most 0.4% to gain. Look again for builds and tests | [binary-receipts](binary-receipts.md) |
| Vibe instead of Meow | **Dropped** for now | 4 of 6 for Bonsai, 0 of 6 for Ministral. Its bash sends each command back with the output and fills the context. Never compared with Meow on the same machine | [vibe-partial](vibe-partial.md) |
| File tools in the first smoke | **Void** | Meow delivered results late in 7 of 12 runs | [batched-results](batched-results.md) |
| Repeated calls in `inventory`, `reservations`, `dispatch` are his habit | **Void** | Partly our fault, the same one | [batched-results](batched-results.md) |
| A grammar of the run shows failures | **No** | 20 of 22 wrong long jobs are faultless sentences. What is wrong is the content | [grammar](grammar.md) |

## 8. Speed

| Idea | Verdict | What happened | Source |
|---|---|---|---|
| A high GPU clock floor | **No** | It starved the memory. Without it 42 became 54 tok/s | [lfm3-gpu-840m](lfm3-gpu-840m.md) |
| Merge small launches | **No** | 48 fewer a token, 66.4 to 66.9 tok/s: noise | same |
| Int8 matrix instructions for passes of a few tokens | **No** | 142 against 90 us and 334 against 238 | same |
| Weights stored unpacked | **No** | Three and a half times as much to read | same |
| A small network that guesses beside the tables | **No** | 1 to 2% if it were free, a loss at 0.3 ms a guess. The bar was 10% | same |
| A table for how replies begin, or more weight for the last message | **No** | Simulated: no change, and 100.7 to 101.3 tok/s | same |
| Long guesses | **No** | One token at a time is best since passes of two became cheap | same |
| Cera | **No** | Slower than llama.cpp on every axis, on all three systems | [lfm3](lfm3.md) |
| AMD's HRX | **No** | 47% of Vulkan's decode and 19% of its prefill | [lfm3](lfm3.md) |
| "Batched doorbells bring nothing" | **Void** | Every runtime comparison before 27 December tested the same library against itself, because of a missing soname. Measured properly later: 66 tok/s with and without | [lfm3-gpu-840m](lfm3-gpu-840m.md) |

## Leads that vanished with more seeds

Each looked good at first, and each would have been believed:

- A list given at the start led by 6.3 points after one seed, nearly all from one job. After three: 0.2.
- "Say what you expect" was perfect in the pilot and led by 6.6 points after one seed. After three it was last.
- The guard won 15 jobs against 12 of 30 in the pilot, where some jobs were picked because files had been destroyed in them. In the test on new jobs: 19 against 19 of 54.
- The stop rule seemed to cost three passes of 54. Over both tests: 78 against 79 of 90.

## What the list says

1. **Words do little to this model.** Eight ways to advise, remind, review or force him are in section 1, and none has a clear gain.
2. **What works takes away a chance to go wrong, or is plain accounting:** a limit on thinking, a stop rule after a checked change, reading nothing twice, a list that no model writes.
3. **His hard failures are wrong results that he accepts.** Neither his neurons nor the grammar nor his own review sees them. Something outside has to check.
4. **Before something is his behaviour, rule out ours.** No `awk` in the sandbox, unclear questions, a command thrown away inside a thought, a runtime compared with itself, results delivered late: each looked like a
   finding first ([oofs](../agents/oofs.md)).

## Not in this list, because nobody has tested them

`ask3` and `facts3` beyond 24 development tasks, seed 211 of the task memory study, the 28 `test` jobs for recovery, deterministic compaction with the real model, changing the sampling in the middle of a thought, and
GLM or Sol as a live guide under matched budgets.
