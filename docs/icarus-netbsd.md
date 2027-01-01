# The NetBSD lookup again: 2 of 3 alone, and GLM gets the third one through

1 January 2027. *"I want you to find me a download link for netbsd for the current platform"*, Bonsai 2 9B on the yoga, 600 seconds, 60 turns. [Plan, limits and grading rules](plan-icarus-netbsd.md), written before the runs. Raw: [evidence/icarus/netbsd](../evidence/icarus/netbsd/).

| run | result | seconds | turns | right link first on screen | rewinds | longest |
|---|---|---:|---:|---|---:|---:|
| alone, seed 1 | **right** | 248.4 | 18 | turn 17, answer one turn later | 0 | 16,467 |
| alone, seed 2 | no answer, turns used up | 550.9 | 60 | turn 60, the last one | 4 | 11,642 |
| alone, seed 3 | **right** | 161.1 | 16 | turn 14, answer two turns later | 0 | 7,957 |
| GLM in the seat, seed 1 | **right** | 254.3 | 18 | turn 17 | 0 | 16,467 |

Each right answer names the official amd64 images of NetBSD 11.1. The first link was opened afterwards from outside: status 206 after a redirect, and the bytes are a bootable image. He did not open the links himself before giving them.
| *extra:* GLM in the seat, seed 2 | **right**, one of three links misspelled | 216.3 | 23 | b1:8, turn 22 | 1 | 4,892 |

**What this shows and what not**
- **The job can be done by him in under five minutes.** In December the one run that counted ended after 60 requests without an answer. Since then tools, sampling, system text and memory have changed, and the pages are live: the difference has no single cause that these runs could name.
- **Recovery did not win a run.** Both right answers came without it. In seed 2 it came too late.
- **GLM's run says nothing about GLM.** With the same seed he did the same 18 turns, word for word. GLM sent four messages (run 8, run 6, run 5, stop), branched nowhere, and took 12.9 seconds. What it did show is judgement: it let good work alone and accepted the right answer. Seed 2, which fails alone, was the better question: see below.
- Nothing was compacted in any of the four, so this is no test of memory.

## Seed 2: a page that is not there

```
b0  1 … 4 ── 5 … 18 searches /distfiles/ for "linux", "x86", "x86_64": a page "404 Not Found", nothing found
        │      (turn 9 shows him the 404; he goes on searching the same page)
        └─ 152 s, third time the same: R2, back to b0:12
           b1  1 … 16 ── 17 … 22 ── 23 … 25 the same on /releases/ and /ports/: nothing found
                 │            └─ 401 s: R4 (wider words), back to b1:22
                 │               b2  1 2 the same again
                 └─ 420 s: R6 (note on what was given up), back to b1:16
                    b3  1 … 5 the same again
                        └─ 468 s: R0, back to the start of the job
                           b4  1 … 9 ── 10 the table with the right link, turn 60 of 60: no turn left to answer
```

- **36 of his 60 calls printed nothing at all.** `curl -s` does not say that a page is missing, and `grep` says nothing when it finds nothing. So "wrong address" and "no such word" look the same to him. 25 of his 58 requests were answered with 404.
- **The words he searches for are wrong:** "linux" and "x86_64", where NetBSD says "amd64". The homepage has the table; what led there in all runs was printing the part around "Get NetBSD" or all links instead of searching for a word.
- **Three ways of going back kept the wrong idea in view**, and he went on with it. Starting over dropped it, and ten turns were enough. The rules try R0 last. That is the same lesson as [`meeting`](icarus.md): where he starts again matters most. It is two jobs, so an idea to test on fresh ones and no reason to change the order for this one.
- The rule needs the same call three times. He varies the call, so the first rewind came at turn 18; 46 of his 60 calls were different, but there were only 18 different answers.

## Seed 2 with GLM: right after 216 seconds

An extra run, done because seed 2 had failed alone ([plan](plan-icarus-netbsd.md)). GLM was not told that. The first 14 turns were the same as alone, word for word.

```
b0  1 2 ── 3 … 14 the missing page again (GLM looked after 4, 9 and 14 turns)
      └─ GLM: R3 (narrow words, temperature 0.2), seed 7, back to b0:2, 12 turns given up
         b1  1 … 6 another missing page, /ftp/ ── 7 homepage ── 8 the table with the links ── 9 answered
```

| seed 2 | first step back | to | result |
|---|---|---|---|
| rules | 152 s, after turn 18 | turn 12, with the missing page in view | no answer, 60 turns |
| GLM | about 2 minutes, after turn 14 | turn 2, before that page | right, 23 turns |

- **GLM saw what the rules cannot:** the calls were all different, the idea was the same. Its note: "Bonsai looped on the 404 distfiles page". It knew a better address and had no way to pass it on.
- **Cost:** 8 messages, 24.7 seconds of the 216.
- **The third of his three links is wrong:** he wrote `NetBSD/NetBSD/` for `NetBSD/` in the address of the CD image, and it leads nowhere. The first two work. The rule written before the runs grades the first link, so the run counts as right; a user who picks the third gets an error. All links in the other right answers work.
- **Not shown:** that it takes GLM. It changed place, seed and temperature at once, and a blind step back to turn 2 might do as well. The control would be that step with other seeds, with and without the narrow words. And one run, on a seed chosen because it fails.

## Time

| seconds | seed 1 | seed 2 | seed 3 | GLM |
|---|---:|---:|---:|---:|
| reading | 159.5 | 300.1 | 77.7 | 155.8 |
| writing | 66.3 | 176.1 | 64.7 | 63.6 |
| tools | 22.7 | 74.8 | 18.6 | 22.1 |
| GLM | | | | 12.9 |
| tokens read / written | 22,949 / 1,848 | 42,722 / 5,450 | 11,755 / 2,079 | 22,949 / 1,848 |
| of these read a second time | 3,582 | 9,204 | 0 | 3,582 |

Most of the time goes into reading whole pages he printed.

## The kept states: two faults fixed, and one more found in these runs

1. **Before:** 192 seconds of the story run went into reading the same prompt again. More room alone did not cure it: after compaction 1,023 known tokens were read again, and going back meant reading everything (66 and 46 seconds).
2. **For these runs:** a spread of states is kept. The story run played again on the yoga gave the same words and tool answers in all 19 turns with nothing read twice. Going back behind a compaction still costs 60 and 40 seconds.
3. **Found here:** when a turn adds fewer than 512 tokens, the state that the next turn needs could be thrown out. The check had no such turns once the room was full. It cost seed 1 about 3,600 tokens of reading, and seed 2 about 9,200 including its rewinds. No result hangs on it: seed 2 ran out of turns with 49 seconds left.

The corrected rule has a test for short steps. Run 1 played again on the yoga with it: the same words and answers in all 18 turns, nothing read twice, 133 seconds of reading for 159. Going back to the middle took 10 and 11 seconds there, with nothing compacted in between.
