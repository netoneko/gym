# Socrates, the debugger

30 December 2026. Brief: [socrates-brief](socrates-brief.md). He is to Sage what jdb was to the JVM: he opens one recorded decision, looks inside, changes a value, lets the model go on, and compares.

    socrates> runs bakery
    socrates> load bakery-add-plain-1
    socrates> seek thinking_close
    socrates> set layer23.l_out[*] 0
    socrates> run
    socrates> compare

`help` lists the rest.

## Who does what

| | Owns | Knows nothing of |
|---|---|---|
| `sage::debug::Port` | the model's parts, checkpoints, changes, branches | tasks, tools, thoughts, which word is chosen |
| `sage-socrates`, `Socrates::ask(Command) -> JSON` | recorded runs, the task world, how words are chosen, comparing | terminals |
| `socrates` | the prompt, the journal | |

The port is an interface inside the program, no network. Specter can use the same port later, and another program can use `ask`.

## What a change is

**The value is changed in the model, not in a copy.** The graph is computed up to the chosen part, the values are read, the new ones are written over them on the GPU, and then the rest is computed.

- A point lies after a word. That word is kept unread, so **a change at a point is made while the word before it is read**, and the next word is the first that can differ.
- It lasts one word, or `for N` words, at most 768. After a `run 5` it counts from where the branch stands. `reset` drops all.
- `inspect` shows the values without planned changes.
- Refused: parts and places that are not there, parts that are not one row a word (such as `new_state`, the running memory), numbers that are not finite.
- A branch has its own copy of the tasks and gets its own receipts. No shell, no files.
- Runs of the sealed test cases are not opened.

## Breakpoints

| Stop | |
|---|---|
| `break layer23.ffn_swiglu[9261] > 0.3` | before a word that brings this neuron above 0.3; `<` for below |
| `break layer23.ffn_swiglu[*] > 20` | the same for any value of the layer; it names the farthest one |
| `break layer23.l_out[*] size > 80` | the length of the whole row, so the layer as one |
| `break odds < 0.6` | where the best next word has less chance than this; it shows the best five |
| `break text task_done` | as soon as the branch has written this |
| `break thinking_close`, `break tool_marker` | after this word is chosen |

`break` lists them, `unbreak N` or `unbreak all` removes them, `run` goes on.

At a value, Sage goes back to **before** the word that made it: `inspect` shows the value, and a `set` or `scale` now still changes it. Going on passes the same word once. Values that are changed there count as changed. `compare` runs the unchanged branch without breakpoints. A row has some neurons that are always large (11776 in layer 23 reached 16 on "The"), so `[*] >` needs a high limit.

A watched run is slower, about 1.5 times on ryzen.

**Going back is cheap.** Socrates keeps the states of places it has been to, in up to 1,024 MB beside the model, and does not read the same text twice: half the time on recorded hunts, and [no bit changed](reuse.md). `--reuse-mb N` sets the limit, `--reuse off` turns it off.

## Many tries from one place

`experiments/dogfood/lab.py` (its head shows how): `explore` runs one place with many seeds, goes on through Bonsai's looks at files until it writes, and gives every forced try an unchanged twin. Before anything runs, **Diogenes** tries to pass the judge without doing the work: nothing, a look, an empty file, a copy, another input. Where he succeeds, the place is refused. Of the eight failed runs that is `chain-1-look-21`, 17 of its 41 turns; the other seven have none. `python3 lab.py check` shows it, `python3 lab_test.py` tests all this without a model.

`choice T P` sets temperature and top_p; at the start 0.7 and 0.8, as in the recorded runs. top_p is cut off first, so where the best token has that share alone, the temperature changes nothing.

`choice_live T P` does the same to the branch as it stands. Its words, its random numbers, its limits and its tasks stay, and the next word that is drawn is the first under the new values. New branches still begin with `choice`. It is refused on a greedy branch, on one that has ended, and after an action that has no answer yet. `show` and `compare` list every switch with the word it holds from; a journal without one comes out as before. Checked so far: only that the command is read correctly. **Not yet checked with the model:** the refusals, that a switch to the same values changes no word, and that a journal with a switch replays exactly.

## Shell jobs, and forced words

Runs of the `look` and `lists` kind open too, after `experiments/dogfood/convert.py`, with `--ctx 12288`. Socrates shows the command a branch decides on and **never runs it**; `next` refuses, as there is no receipt. Whoever asks him has to run it in a sandbox. `answer ["OUTPUT\nExit status: 0"]`, a JSON list with one text for each command, then gives the branch what the sandbox said, in the server's words, and it goes on. On the 168 `look` runs that made the recorded words at all 3,998 places. These runs were kept without the odds of their words, so `verify` has nothing to compare.

`count TEXT` says how many tokens a text is. `force TEXT` puts up to 8 tokens into a branch as if the model had written them, before the next `run`. Marks that end a thought, begin a call or end a turn are refused. `run` and `show` list what was forced, and where.

## What is exact, and what is not

| | |
|---|---|
| `times 1`, for all 12,288 neurons of layer 23, 20 words | same words, odds 0.0000 bits apart |
| A session of 14 commands, repeated from its journal | 14 of 14 the same, bit for bit |
| All recorded calls again in Socrates' task world | 274 runs, 274 calls, all the same |
| `verify` on one recorded run: odds of 65 words | median difference 0.000005, largest 0.016 (natural logarithm) |

**A branch is not the recorded run.** That was chosen at random by llama-server, whose random numbers cannot be continued. A branch is greedy, or uses `seed N` with the same settings and other random numbers. So always `compare` with the branch without changes, not with the recording. `verify` tells whether the model gives the recorded words the recorded odds.

A thought is closed after 256 words, as in the recordings, but the words that close it may differ slightly.

## Start

    cargo build --release -p sage-socrates --features vulkan
    socrates MODEL TRACES --gpu-layers 99 --journal my.jsonl
    socrates MODEL TRACES --gpu-layers 99 --again my.jsonl     # repeats it and compares every result

`TRACES` is a folder of runs made by `experiments/intent/run.py`, with `manifest.json` for the model's hash. `--json` gives a JSON object for each command. The environment for building is that of Sage. An example to repeat: `evidence/socrates/`.

Starting takes 7.5 s on ryzen, 4 s with `--no-hash`, which then does not check the model; a decision of 60 words 4 to 5 s. The context is 4,096 words.

### On the yoga, under Akuma

`socrates` in a shell on the yoga. He uses the GPU there (HIP), with the 225 files of the search cases in `/root/socrates/runs`. **The GPU has one owner at a time, so the Bonsai server has to be stopped first**; the command says how.

The session with the breakpoints stopped at the same words as on ryzen and wrote the same. The values differ a little (9261 was 0.3045 instead of 0.3036), because the two GPUs compute differently. A decision of 53 words took 1.4 s, on ryzen 2.0.

`--no-mmap` is needed: with the model file mapped, Akuma could not supply one of its pages and the program died (signal 11, "no PTE" inside the mapping). llama-server there runs with `--load-mode none` for the same reason.

Built in an Alpine 3.25 root on ryzen, llama.cpp a5c906e23, with the yoga's own `variants/q2p/libggml-hip.so.1`: `socrates` f93075d4, `libllama.so.1` a1bf75d2, `libggml-base.so.1` 96da0a18 (md5).

## Two first looks, no findings

- Everything that layer 23 passes on set to 0 for the word `</think>`: the odds of the next word moved by 5.6 bits, Bonsai wrote `</think>` once more, then made the right call.
- Layer 23 of an "add" request put into a "write" request at the end of the prompt: nothing changed (0.0001 bits). At that place both runs are about to begin with the same words.

One run each, greedy. They show that the tool works, and nothing about tasks.

## Not there yet

- The running memory of the 24 memory layers (`new_state`) cannot be read or changed.
- Only the word being read can be changed, not one further back.
- The rules of `sage-machine` are not shown in the listing.
- One action at a time: a branch ends with its first call or answer.
