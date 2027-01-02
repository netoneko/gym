# LFM3 1.7B on the 63 short tasks

**PRELIMINARY, 2 January 2027: the first of four rounds.** [Plan](plan-nl3-lfm3.md), written before. Same runner, prompt, tools, limits and grade as [Bonsai](nl3.md). Evidence: `evidence/nl3-lfm3`.

| Of 63, seed 1 | LFM3 1.7B | Bonsai 9B |
|---|---:|---:|
| Passed as graded: his last output, and the files | 33 (52 %) | 40 (63 %) |
| One of his outputs would have passed | 35 | 47 |
| **Right when all answers are read** | **44 (70 %)** | **49 (78 %)** |
| Open to taste | 3 | 4 |
| Wrong | 16 | 10 |
| Seconds a task, mean / median | 15.3 / 9.2 | 35.1 / 25.2 |

One round each: five tasks can be chance. Expected were 25 to 33 as graded and 33 to 40 read; the second was too low.

Read by one person (Claude), knowing the grades:
- **Failed and right (15):** fs1-0, fs1-13, fs1-26, fs1-32, fs1-47, fs1-52, fs1-8, fs4-15 (and left a file nobody asked for), fs4-26, nl-11343, nl-11488, nl-2733, nl-5946, nl-6391, nl-7206.
- **Passed and wrong (3):** nl-10355 (left out a subfolder's file, as Bonsai did), nl-11650 (one path wrong), nl-8584 (says 2, there are 3).
- **Open to taste (3):** fs1-55 (passed; files where folders were asked, his own script among them), nl-12491, nl-6404 (printed the right lines and cut the file too).
- **Failed and wrong (13):** fs1-15, fs1-29, fs1-58, fs4-20, fs4-24, nl-10395, nl-1174, nl-1439, nl-321, nl-5002, nl-6422, nl-7813, nl-8889.

Eight of Bonsai's ten wrong ones are wrong here too, in mostly the same way: nl-10355, nl-6422, nl-10395, nl-1174, fs1-29, nl-7813, fs1-58, nl-8889. He got nl-7139 and nl-9936, which Bonsai did not.
