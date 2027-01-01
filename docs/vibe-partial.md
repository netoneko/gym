# Meow and Vibe: first look (1 January 2027)

Twenty runs, one seed: eight of Ministral on the yoga before the change, then the trimmed Vibe on ryzen, six with each model. Plan, with the change on the way: [plan-vibe.md](plan-vibe.md). Rows with every turn: `evidence/vibe/partial.jsonl`. **Nothing here names a winner.**

## The trimmed Vibe on ryzen, both models

| Task | Ministral | Bonsai |
|---|---|---|
| preferences | wrong, 16 s | right, 60 s |
| inventory | partly, 106 s | right, 58 s |
| elapsed | wrong, 190 s | right, 421 s |
| meeting | wrong, 18 s | wrong, 465 s |
| dispatch | wrong, 50 s | wrong, 49 s |
| reservations | partly, 54 s | right, 70 s |
| **Right** | **0 of 6** | **4 of 6** |

- **Bonsai got `elapsed` right,** which he had not in four tries in Meow, each of them partly. That was with a smaller context and another grader, which can be kinder: a reason to run Meow here, not a result.
- **`dispatch`:** he repaired the capitals, the spaces and the order, and left `= int(...)` where the sum needs `+=`. He looked at the wrong output and called it done.
- **`meeting`: Vibe's bash sends the whole command back with its output.** He writes long programs in the shell, so each is in the context twice. It was compacted twice in 12 requests.
- **After a compaction Bonsai made lines up.** In the uncounted check his summary said which files he had read and not what stood in them. He then wrote six first lines: three are in no file, and he said it was done. He did not read the files again.

## Ministral before the change

| Task | Meow (yoga) | Stock Vibe (yoga) | Trimmed Vibe (ryzen) |
|---|---|---|---|
| preferences | right, 11 s | wrong, 33 s | wrong, 16 s |
| inventory | partly, 24 s | wrong, 600 s | partly, 106 s |
| elapsed | wrong, 28 s | wrong, 88 s | wrong, 190 s |
| meeting | wrong, 5 s | wrong, 61 s | wrong, 18 s |
| First prompt | about 500 tokens | 7,400 | 3,260 |

Times on different machines cannot be compared. Meow has not run on ryzen yet.

## What was seen

1. **Stock Vibe's compaction cannot work with Ministral on this server.** Its request for a summary, and its first request after one, break the order of turns that Mistral's template demands. Each is refused, and Vibe repeats it until the time is over (`inventory`).
2. **In `elapsed` and `meeting`, in stock Vibe, he used no tool at all.** He wrote the script into his answer, or asked for files that were in the folder. In Meow he at least tried `elapsed`. Whether the long prompt does this is open.
3. **The edit tool guards against a blind edit, not against a poor one.** In the preflight it refused made-up old text, and he then read the file. In `preferences` stock Vibe changed a colour, and the trimmed one removed one of two bad commas; both left broken JSON and said it was fine. Neither had loaded the file to see.
4. **`run_typescript` cost him turns:** three programs in `inventory`, none of which worked. Vibe's settings cannot switch it off; the proxy takes it out.

## Compaction after the repair

Every request now gets through: summary, second summary, the next turn. **The check itself was not passed:** Ministral had to read six files and write the first line of each. After the compaction he wrote only the last one and asked whether to go on. When the refused request was sent again by hand, he had written all six. So the mechanism works and the model is unsure after it. The two summaries took 67 seconds.

## What is missing

Meow on ryzen with both models, twelve runs, not started. Without them this compares two models in one harness and not two harnesses.
