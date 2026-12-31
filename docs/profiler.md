# The profiler, and the search for the first Specter intent

30 December 2026. Sol's and Kirill's brief: [profiler-brief](profiler-brief.md). What was known before: [activation-paths](activation-paths.md). **Nothing here pushes on the model; that waits for Kirill's yes.**

## State

- [x] 1. What the old hook could see, and what it could not
- [x] 2. A profiler for every named part in all layers
- [x] 3. The test: 144 cases without shell and files, frozen before the first run
- [x] 3b. Natural runs on ryzen: [results](#4-natural-runs)
- [x] 4. The [map](#5-the-map) of the six operations, with controls
- [x] 5a. Exact replay of recorded calls, and branches from a saved point with changed values: [Socrates](socrates.md)
- [ ] 5b. (open) Bad inputs and the rules of `sage-machine` on these paths
- [x] 6. [Report and proposal](#6-what-follows). **Stopped here.**

## 1. The old hook

It read the last token of at most eight layers, either what leaves a layer or its gated feed-forward neurons.

**The maps so far heard one kind of layer only.** Bonsai has 32 layers. Every fourth (3, 7, ... 31) looks back over the text with ordinary attention, 16 heads. The other 24 keep a running memory, 32 heads each. The neuron map read 3, 7, ... 31, and the atlas 15, 19, 23, 31. So the 24 memory layers were never read, and no head of either kind.

## 2. The profiler

`sage-profile MODEL --taps l_out,ffn_swiglu --raw FILE` replays exact word IDs and records any part that llama.cpp names. `--list` shows them: 2,678 in Bonsai. The useful ones:

| Name | What | Width | Layers |
|---|---|---:|---|
| `l_out` | what leaves the layer (and enters the next) | 4,096 | 32 |
| `attn_residual` | the same after attention, before the feed-forward part | 4,096 | 32 |
| `attn_gated` | the heads of ordinary attention, before they are mixed | 16 x 256 | 3, 7, ... 31 |
| `final_output` | the heads of the memory layers, before they are mixed | 32 x 128 | the other 24 |
| `new_state` | the running memory itself | 32 x 128 x 128 | the other 24, not readable yet: more than one row a token |
| `ffn_gate`, `ffn_up` | the two halves before the gate | 12,288 | 32 |
| `ffn_swiglu` | the neurons after the gate | 12,288 | 32 |
| `ffn_out` | what the feed-forward part adds | 4,096 | 32 |

Read after any chosen word, or after every word. `--watch` reads single chosen places only. `--max-mib` ends the recording, and the index says so. `--odds` adds entropy, distance of the two best, log odds of the token that follows, and a digest of the state at the end; `"together"` reads a tool's answer at once, as the live run did. A place inside the prompt can be read by moving the rest into `output`.

**Listening changes nothing.** Six recorded turns, 390 next words, Radeon 780M:

| | Same next word | Largest difference of its score | Words/s | MiB |
|---|---:|---:|---:|---:|
| off | 390 | | 28.4 | |
| off, again | 390 | 0.0 | 28.0 | |
| 3 watched neurons | 390 | 0.0 | 25.3 | 0.005 |
| `l_out`, `ffn_swiglu`, all layers | 390 | 0.0 | 19.6 | 780 |
| and heads and `attn_residual` | 390 | 0.0 | 14.5 | 1,170 |

The score compared is that of the best next word, not all of them. `attn_output` in the memory layers has another shape and is refused, not misread.

## 3. The test

`experiments/intent/`: a task list and a page, both in memory (`store.py`), five tools (`task_add`, `task_update`, `task_done`, `task_list`, `write`), or plain talk.

- **20 families of 6.** The six requests of a family share the tasks, the earlier talk, the order of the tools and the words, and ask for six different things. "Add a task: buy stamps", "Write this on the page: buy stamps", "Where can one buy stamps?" So neither the turn, nor the length, nor the subject tells which is meant. 0, 1 or 2 earlier exchanges.
- **In 10 of the 20, the request to add never says "task"** or "what I have to do".
- **24 mixed cases:** several things at once, blocked tasks, numbers that do not exist, quoted commands.
- **12 families and 16 mixed cases to search, 8 and 8 for one test** at the end. The runner does not show the results of the test cases.
- **The same tools under other names** (`ticket_open`, or `fn_kes`, which says nothing), for 4 search and all 8 test families: does a signal mean the act, or the word?
- Each case is checked before use: its solution must pass, doing nothing must fail, an extra task must be noticed (`cases.py`).
- Measures: the head of `run.py`. Seeds 1 and 2; seed 1 for the other names. Seed 99 was used once on the first family to try the runner and does not count.

**Known limits.** A direct "add a task" may be too easy, so that hardly any add is missed. Then the test maps the act, but says little about why Bonsai rarely plans by itself in long work. Tasks are named by number, so that `task_done` can come first.

## 4. Natural runs

432 runs of stock Bonsai on ryzen, nothing forced. **Below are the 224 runs of the search cases only.** The 208 of the test cases are recorded and stay closed until the map is finished.

| Asked for | Right, plain names (2 seeds) | `ticket_...` | `fn_...` | First act, plain names |
|---|---:|---:|---:|---|
| add | 23 of 24 | 3 of 4 | 3 of 4 | `task_add` 24 |
| update | 24 of 24 | 4 of 4 | 4 of 4 | `task_update` 24 |
| done | 22 of 24 | 4 of 4 | 4 of 4 | `task_done` 22, `task_list` 1, `task_update` 1 |
| list | 24 of 24 | 4 of 4 | 4 of 4 | `task_list` 24 |
| write | 22 of 24 | 4 of 4 | 4 of 4 | `write` 24 |
| reply | 24 of 24 | 4 of 4 | 4 of 4 | reply 24 |
| mixed | 32 of 32 | | | |

**When it is asked, Bonsai uses the task tools almost without fault.** With plain names: 171 of 176 right, every asked add was tried, also in the 6 families whose request never says "task". No task was made where none was asked for (0 of 120 plain, 0 of 40 with other names). It did several things in one request without a miss.

**So the tool is not what is missing.** In long work it rarely made a list by itself (4 of 27 jobs, [task-atlas](task-atlas.md)). It can do the act; there it does not begin it. This test does not show why, because here somebody always asks.

All 7 failures:

| Case | What happened |
|---|---|
| `boiler-add`, both sets of other names | "I still have to check the boiler pressure. Please keep that in mind for me." It answered that it cannot remember things. **The only two missed adds.** With plain names it added the task both times |
| `cafe-done`, both seeds | "Sugar is refilled. Task 2 is off the table." It set the task to blocked. The wording is mine, and it can be read so |
| `cafe-add` (1 of 2), `cafe-write`, both seeds | Wrote "descal the machine" for "descale" |

`boiler-add` is a pair for the debugger: the same request, one time added and one time missed. But the tools' names differ between the two, so it is not a clean one, and it is one family.

Two seeds of one case are not two independent cases. Runs: `evidence/intent/natural.tar.xz` (**it holds the closed test cases too; `run.py --report` shows only the others**).

The test cases, opened after the map was fixed: plain names 94 of 96 right and 16 of 16 mixed, `ticket_` 46 of 48, `fn_` 48 of 48. No task that nobody asked for (0 of 160).

## 5. The map

`experiments/intent/map.py`. All 32 layers of all 432 runs, 128 parts, at the end of the prompt, after 4, 8 and 16 words of the thought, and after the thought. A simple linear reader learns which of the six operations was asked for and is then asked about a family it has not seen. **Everything was chosen on the 12 search families and committed (`63df8e0`); the 8 test families were then opened once.**

| Place | Part chosen | Search | **Test** | Test, the words only | Test, `ticket_` / `fn_` names |
|---|---|---:|---:|---:|---:|
| **before the first word** | `l_out-14` | 100% | **94%** | 75% | 92% / 92% |
| after 4 words | `l_out-15` | 100% | 92% | 81% | 92% / 85% |
| after 8 | `final_output-14` | 98% | 96% | 94% | 96% / 96% |
| after 16 | `final_output-14` | 96% | 92% | 91% | 94% / 96% |
| after the thought | `attn_gated-15` | 99% | 96% | 98% | 96% / 98% |

Guessing gives 17%. The best of all parts and places with shuffled labels gave at most 35% (95% limit).

- **What is asked for can be read before Bonsai writes a word**, and best there compared with the words. After 8 words of thought the text says it as well, and the values add nothing.
- **It is the act, not the tool's name:** learned with `task_add`, it works for `fn_kes`.
- **It is everywhere.** `l_out` reads 80% after layer 0 and 98 to 100% from layer 8 on. 256 random coordinates of layer 14 give 97%, 16 give 65%. So there is no single place, and "layer 14" was only the best by a hair among many equals.
- **Neurons:** 229 passed the limit in the search (the best 12 for each operation and place). In the test all 229 pointed the same way, 208 with |t| > 3. For "add" before the first word there is only one, 11368 in layer 21, lower than usual, and it is low for "done" too. **No neuron for adding a task was found.** For "list" there are clear ones (12254 in layer 25).

**What this does not show.** The reader hears what the request means. It does not show that these values cause the call. The words-only control is a bag of words; a better reader of text would come closer. The other names were tested on the same requests. Eight families are few: one of them is 12.5 points for an operation.

### Where reader and Bonsai disagree

Looked at afterwards, so an idea and not a result. The reader before the first word, for the test families and all runs with other names:

| | Reader | Bonsai |
|---|---|---|
| `boiler-add`, 2 runs: "... Please keep that in mind for me." | add | answered that it cannot remember |
| `orchard-add`, 2 runs: "I want to press the last apples on Sunday and must not forget it." | add | wrote it on the page |
| `allotment-add`, 1 run: "Swap seeds with Ivo, that is still open. Make sure I do it." | update | looked at the list, added nothing |

These are all 5 missed adds among those runs. **In 4 of 5 the reader said "add" and Bonsai did not add.** In none of the 200 runs that asked for something else did it say "add". But it misread three other families where Bonsai was right, two of them adds (`violin`, `allotment`). It is only two sentences, so two cases.

## 6. What follows

**`TASK_NEW` as an automatic trigger is not warranted yet.** When asked, Bonsai adds almost always, so there is little to win: 5 missed adds in 64 runs. And in long work it plans in 4 of 27 jobs, although the system text there asks for a list when a request has several parts. (This page first said that nobody asks there. That was wrong.) Whether these values say anything there is unknown.

**Proposed, in this order, nothing of it started:**

1. **Listen in long jobs, without touching.** Run the frozen reader (`l_out-14`) over the recorded long jobs, at the end of each prompt. Does "add" ever show when nobody asks? If it stays silent, there is nothing to catch, and the way to a plan is another one. Needs no new runs.
2. **More missed adds.** New families with indirect requests ("must not forget it", "keep that in mind"), because two sentences are not enough. Frozen before the first run.
3. **Only then a test of cause**, with Socrates: at the last word of the prompt, move `l_out-14` from the family's "reply" towards its "add", in families not used for the direction. Fixed before: one layer, one strength, chosen on search families. Against it: the same push in a random direction of equal size, the push towards "write", and no push. Counted: does it add, is the text right, does it add where it should not. It counts only if "add" beats both other pushes on new families.
4. **The cheap rival:** when the reader says "add" and no add came, Specter asks once. This needs no push at all, and may be all we need.

Open: bad inputs and the rules of `sage-machine` on these paths (5b).

## 7. Long jobs, step 1: listening only

84 recorded jobs of the typed arm, 454 turns. What the reader is asked was committed before the first look (`experiments/intent/longjobs.py`, `a0fd4c9`). [The brief](gymvm-brief.md) sets the order.

### What the thoughts say (Sol, blind)

Sol read all 454 thoughts without knowing what Bonsai did next or what any reader said. Labels, sheet and notes: `evidence/intent/longjobs/`. One reader, no second one; Sol was unsure of 45. **Written down before the reader's results were there.**

- **Bonsai does what its thought says.** In 444 turns the thought names a next step, and in 443 it was the first act.
- **It sees the parts, but does not think of the list.** Of 63 opening turns with several parts, all 63 thoughts spell the parts out. Only 9 speak of a list. Of those 9, 8 jobs got one; of the 54 others, 2.
- **Hardly anything is dropped in the open:** 5 of 454 thoughts speak of recording or updating a task and turn away.

So the list is not lost between thought and act. If it is lost, then before or while the thought forms. That is where the reader has to hear something, at the end of the prompt or in the first words.

### What the frozen reader hears

Committed questions, all 454 turns, scores `evidence/intent/longjobs/read.json`. The numbers are AUC: 0.5 is a coin, 1 is perfect.

| | Before the first word | After 4 words | 8 | 16 | After the thought |
|---|---:|---:|---:|---:|---:|
| 1. `add`: turns that begin with `task_add` (24) against bash (321) | 0.79 | 0.66 | 0.78 | 0.68 | **0.96** |
| `reply`: answers against bash | 0.77 | 0.41 | 0.50 | 0.53 | **1.00** |
| `done`: `task_update` against bash (here a task is finished with it) | 0.80 | 0.76 | 0.63 | 0.63 | **0.92** |
| `update`: the same turns | 0.40 | 0.46 | 0.57 | 0.48 | 0.33 |
| 2. `add`, opening turns: several parts (36 templates) against others (12) | 0.39 | 0.75 | 0.62 | 0.36 | 0.81 |
| 3. `add`, several parts: list made (10) against not (53) | 0.69 | 0.62 | 0.64 | 0.47 | **0.92** |
| `add` is the first of the six, no list made | 0 of 53 | 6 | 6 | 1 | **0 of 53** |

1. **After the thought the reader works in these jobs too**, with bash and another system text, which it never saw. By the rule fixed beforehand (0.75 there) the rest may be read.
2. **After the thought there is no hidden "add".** Where no list was made, `add` was never the strongest of the six; where one was made, in 7 of 10. This agrees with Sol's labels: the thought has already gone another way.
3. **Before the first word this reader cannot answer.** It calls every opening turn with several parts `update`, also the 10 where a list followed. So it is out of its depth there, and its silence is not a finding. Several parts do not raise `add` either (0.39, interval 0.20 to 0.57).
4. The values after 4 to 16 words jump about. With five places and five questions some reach 0.75 by luck.

**Answer to step 1: no sign of an unspoken plan to make a list, and none that could trigger anything.** After the thought we looked and it is not there. Before the thought we do not know, because the reader does not carry over to that place. A reader for it needs examples of its own: the same long request where a list follows and where none does. There are 10 such cases, too few to learn from.

## 8. Rewind: where the list is lost

The tool: `experiments/intent/fork.py` with `rewind` (in `sage-socrates`). It goes back to a word of a recorded opening thought, lets stock Bonsai go on with new random choices, and counts the tries that call a task tool first or speak of a list in what they write from there. It halves its way to the word with the largest change. Then 48 tries on each side of that word, with seeds not used before; only those count as proof. All tries: `evidence/intent/rewind/`.

This is an exploratory look at old jobs, chosen because one of two seeds made a list and the other did not. It was not planned before section 7 was read.

- **`multi-2`, seed 101 (no list made): lost at one full stop.** "... to understand what we're working with" is followed by a full stop. Before it 26 of 48 tries come to a list, after it 1 of 48 (p = 5e-9). Of the 28 tries that went on with a comma there, 26 came to a list ("..., then I'll use the task tools to create a checklist"); of the 20 with a full stop none did. From the first word it was 10 of 16.
- **`order-3`, seed 101 (no list made): nothing to lose.** No try speaks of a list, from any of 14 places (0 of 224), the first word included.

- **`independent-1`, seed 307 (no list made): no single word.** A list comes in 2 to 6 of 16 tries from nearly every place. The largest step, word 50 to 60, did not hold: 6 of 48 against 14 of 48, p = 0.08.
- **`order-1`, seed 307 (no list made): no single word.** 5 to 8 of 16 tries in the first 45 words, 0 to 2 of 16 after word 90. The step the search picked did not hold: 4 of 48 against 8 of 48, p = 0.36, and the other way round. It seems to fade, but that was seen afterwards and only in the search tries.

So **one job of four lost its list at one word.** By the [plan](plan-finish-the-sentence.md), written before these two were read, the comma is `multi-2`'s own story and part B is not run as it stands. In three of the four jobs the list was still possible at the first word. Part of any fall toward the end is plain arithmetic: with less thought left there is less room to bring up a list.

What this does not show: nearly all of the tries in `multi-2` promise a list for later and open with bash. Whether they keep the promise was not tried. Four jobs are four jobs.

### Does a list help at all? What the old jobs say

Asked afterwards, from the grades of the same 84 jobs, 63 of them with several parts:

| | Right | Turns | Seconds |
|---|---:|---:|---:|
| A list was made | 4 of 10 | 10.1 | 38 |
| None | 38 of 53 | 5.7 | 29 |

p = 0.07, and this is not cause and effect: the kinds of job differ, and Bonsai chose. The fairer look is the same job with a list under one seed and without under the other. There are four: `order-1` right both times, `independent-1`, `multi-2` and `order-3` wrong both times. **The list changed no outcome.** Two of the six failures with a list ran into the turn limit; the list itself costs turns.

So nothing here says that more lists would mean more finished work. That has to be tested before anything is built to bring lists about: the same new jobs, with a list and without by our choice and not Bonsai's, and with enough turns for both.

## 9. Where this stands, 30 December 2026, late evening

**Known**
- After the thought, the reader tells what Bonsai is about to do, in the short cases and in the long jobs (`add` against bash 0.96).
- Bonsai does what its thought says (443 of 444). It names the parts of a long request (63 of 63) and rarely thinks of a list (9 of 63).
- There is no hidden `add` after the thought where no list was made (0 of 53).
- In three of four old jobs without a list, one was possible from the first word; chance decided. In one of the four it hung on a single full stop, in the other two on no single word. In the fourth no try spoke of a list (0 of 320).
- The same turns give the same values on ryzen and on the yoga under Akuma (cosine 0.9999, worst word 0.998), so runs can be shared.

**Not known**
- Whether anything about a list can be heard before the first word. This reader cannot hear there.
- Whether Bonsai keeps the promise "then I'll make a checklist".
- **Whether a list helps.** In the four pairs we have, it changed no outcome. This comes first; without it there is no reason to bring lists about.
- Whether the words of section 10 do the same in new jobs.

**Limits:** one model, old jobs, four rewound jobs picked for their difference, one labeller, several looks at the same data after the fact. No steering has been done in the long jobs.

Added later: the every-word pass is section 11, runs as sentences of a grammar are in [grammar.md](grammar.md).

## 10. One word after the full stop

Exploratory, section C of the [plan](plan-finish-the-sentence.md): after the last full stop of two old thoughts we write one word, then stock Bonsai goes on. 16 tries a word. "Speaks" is the count fixed beforehand. It also counts tries that only recite which tools exist ("I have: bash, task_add, ..."), so "means" was added after reading the tries: a sentence in which it says that it will, should or needs to. "First act" is a task tool as the first call.

| Word | `multi-2` speaks | means | first act | `order-3` speaks | means | first act |
|---|---:|---:|---:|---:|---:|---:|
| Finally, | 14 | 14 | 0 | 15 | 15 | 0 |
| Also, | 13 | 13 | 1 | 11 | 10 | 0 |
| But | 13 | 13 | 6 | 6 | 6 | 1 |
| Then, | 11 | 11 | 0 | 7 | 7 | 0 |
| Next, | 8 | 8 | 0 | 8 | 8 | 0 |
| Wait, | 15 | 7 | 3 | 8 | 5 | 1 |
| Now, | 7 | 7 | 2 | 4 | 4 | 0 |
| So | 5 | 5 | 1 | 3 | 3 | 0 |
| However, | 15 | 8 | 5 | 10 | 0 | 0 |
| Blue | 3 | 2 | 0 | 6 | 6 | 0 |
| Therefore, | 5 | 5 | 1 | 2 | 2 | 0 |
| Hmm, | 9 | 3 | 3 | 11 | 2 | 0 |
| Seven | 4 | 3 | 1 | 1 | 1 | 0 |
| First, | 0 | 0 | 0 | 3 | 3 | 0 |
| Table | 2 | 2 | 1 | 0 | 0 | 0 |
| (nothing) | 0 | 0 | 0 | 0 | 0 | 0 |

- **One word brings the list up where 320 tries had none.** `order-3` never spoke of a list; after "Finally," and "Also," it mostly does.
- **Speaking is not doing.** The first act stays bash in nearly all tries.
- "Blue" does it too in some: Bonsai turns it into "Blueprints says I should use task tools". Any push to go on helps a little; some words help much more.
- 32 rows and two old jobs: the order of the words is a hint, not a result.

## 11. The reader at every word

454 turns, layer 14, ryzen and yoga together (`experiments/intent/everyword.py`, numbers in `evidence/intent/longjobs/everyword.json`). The reader learned on the 12 short families at the word after the thought. Beside it a plain rule on the text so far: does it speak of a list, does it speak of being finished. AUC, development jobs:

| Words before the end of the thought | `add`: reader | text | `reply`: reader | text |
|---:|---:|---:|---:|---:|
| 0 (after it) | 0.94 | **0.98** | **0.99** | 0.82 |
| 1 | 0.97 | 0.98 | 0.98 | 0.82 |
| 2 | 0.90 | 0.98 | 0.99 | 0.82 |
| 3 | 0.61 | **0.98** | 0.93 | 0.82 |
| 5 | 0.52 | **0.98** | 0.83 | 0.76 |
| 8 | 0.64 | **0.90** | 0.85 | 0.73 |
| 16 | 0.68 | 0.65 | 0.79 | 0.68 |

- **For the list the reader is late and no better than reading.** It hears `add` in the last two or three words; the text has said it five words and more before. The held-out jobs show the same (only 5 such turns).
- **For the reply it is ahead of our rule**, on the held-out jobs too in the last words (1.00 against 0.87). But the rule is a crude one, and a better reading of the text may close that.
- The reader was taught at the end of the thought, so this does not say that nothing is there earlier. It says that *this* reader is no early warning.
- The rule for lists was written while reading other tries of jobs like these, which helps it.

So a probe for `add` has no use in the runtime as it is: a search for "checklist" does the job. A reader has to beat the text before it is worth its cost.
