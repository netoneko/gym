# Meow and Vibe: first look (1 January 2027)

Ten runs, all with Ministral 3 3B, one seed. Bonsai has no graded run yet. Plan, with the change on the way: [plan-vibe.md](plan-vibe.md). Rows with every turn: `evidence/vibe/partial.jsonl`. **Nothing here names a winner.**

| Task | Meow (yoga) | Stock Vibe (yoga) | Trimmed Vibe (ryzen) |
|---|---|---|---|
| preferences | right, 11 s | wrong, 33 s | wrong, 16 s |
| inventory | partly, 24 s | wrong, 600 s | partly, 106 s |
| elapsed | wrong, 28 s | wrong, 88 s | to come |
| meeting | wrong, 5 s | wrong, 61 s | to come |
| First prompt | about 500 tokens | 7,400 | 3,260 |

Times on different machines cannot be compared. Meow has not run on ryzen yet.

## What was seen

1. **Stock Vibe's compaction cannot work with Ministral on this server.** Its request for a summary, and its first request after one, break the order of turns that Mistral's template demands. Each is refused, and Vibe repeats it until the time is over (`inventory`).
2. **In `elapsed` and `meeting`, in stock Vibe, he used no tool at all.** He wrote the script into his answer, or asked for files that were in the folder. In Meow he at least tried `elapsed`. Whether the long prompt does this is open.
3. **The edit tool guards against a blind edit, not against a poor one.** In the preflight it refused made-up old text, and he then read the file. In `preferences` stock Vibe changed a colour, and the trimmed one removed one of two bad commas; both left broken JSON and said it was fine. Neither had loaded the file to see.
4. **`run_typescript` cost him turns:** three programs in `inventory`, none of which worked. Vibe's settings cannot switch it off; the proxy takes it out.

## Compaction after the repair

Every request now gets through: summary, second summary, the next turn. **The check itself was not passed:** Ministral had to read six files and write the first line of each. After the compaction he wrote only the last one and asked whether to go on. When the refused request was sent again by hand, he had written all six. So the mechanism works and the model is unsure after it. The two summaries took 67 seconds.

## Running

The rest of Ministral's six tasks in the trimmed Vibe, then Bonsai's six, on ryzen. The question of the brief needs Meow on ryzen with both models as well: twelve runs, not started.
