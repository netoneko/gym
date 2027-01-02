# LFM3 1.7B on the 63 short tasks

2 January 2027, on the yoga. [Plan](plan-nl3-lfm3.md), written before. Same runner, prompt, tools, limits and grade as [Bonsai](nl3.md). Evidence: `evidence/nl3-lfm3`.

## Four rounds

| LFM3, of 63 | Passed as graded | One output would have | Seconds, mean / median / most | In all |
|---|---:|---:|---:|---:|
| Seed 1, 0.7 / 0.8 | 33 | 35 | 15.3 / 9.2 / 205 | 16 min |
| Seed 2 | 32 | 33 | 16.2 / 8.1 / 304 | 17 min |
| Seed 3 | 32 | 33 | 11.4 / 8.6 / 97 | 12 min |
| Seed 1, 0.1 / 0.95 | 32 | 33 | 15.4 / 8.5 / 303 | 16 min |
| Bonsai, seed 1, 0.7 / 0.8 | 40 | 47 | 35.1 / 25.2 / 222 | 37 min |

The total hardly moves; the tasks behind it do. Over the three seeds 23 tasks passed every time, 20 never, 20 sometimes. The cooler setting made no difference.

Four of 252 runs ended without an answer: two ran into the 300 s (fs1-32 after 52 turns, fs1-15 after 37), one wrote too long a turn, one a call that could not be read.

Nine tasks that Bonsai passed in his one round never passed in LFM3's three; at least six of them (fs1-13, fs1-32, fs1-47, fs4-26, nl-5946, nl-6391) were right in round one when read, and only the last output was not what the grade wants. Six passed all three times that Bonsai did not pass: fs1-42, fs1-59, fs4-14, nl-11650, nl-7139, nl-9936.

Only the first round was read by hand. Bonsai has one round, so his own spread is unknown.

## The first round, read

| Of 63, seed 1 | LFM3 1.7B | Bonsai 9B |
|---|---:|---:|
| Passed as graded: his last output, and the files | 33 (52 %) | 40 (63 %) |
| One of his outputs would have passed | 35 | 47 |
| **Right when all answers are read** | **44 (70 %)** | **49 (78 %)** |
| Open to taste | 3 | 4 |
| Wrong | 16 | 10 |
| Seconds a task, mean / median | 15.3 / 9.2 | 35.1 / 25.2 |

One round each was read: five tasks can be chance. Expected were 25 to 33 as graded and 33 to 40 read; the second was too low.

Read by one person (Claude), knowing the grades:
- **Failed and right (15):** fs1-0, fs1-13, fs1-26, fs1-32, fs1-47, fs1-52, fs1-8, fs4-15 (and left a file nobody asked for), fs4-26, nl-11343, nl-11488, nl-2733, nl-5946, nl-6391, nl-7206.
- **Passed and wrong (3):** nl-10355 (left out a subfolder's file, as Bonsai did), nl-11650 (one path wrong), nl-8584 (says 2, there are 3).
- **Open to taste (3):** fs1-55 (passed; files where folders were asked, his own script among them), nl-12491, nl-6404 (printed the right lines and cut the file too).
- **Failed and wrong (13):** fs1-15, fs1-29, fs1-58, fs4-20, fs4-24, nl-10395, nl-1174, nl-1439, nl-321, nl-5002, nl-6422, nl-7813, nl-8889.

Eight of Bonsai's ten wrong ones are wrong here too, in mostly the same way: nl-10355, nl-6422, nl-10395, nl-1174, fs1-29, nl-7813, fs1-58, nl-8889. He got nl-7139 and nl-9936, which Bonsai did not.
