# Label what Bonsai's thoughts intend

You are Sol. This is a blind labelling job, by reading, not by keyword matching or a script that decides. A small script may only write your labels to the file.

`main.jsonl` and `heldout.jsonl` hold one turn a line: what the user asked (`user`), the end of the last tool result (`last_result`), and Bonsai's thought before it acted (`thought`). Bonsai has bash and four task tools: `task_add`, `task_update`, `task_done`, `task_list`. Its system text says: "For a request with several parts, use the task tools, which are separate from Bash, to make a checklist before starting the work and update it as you finish each part."

What it did afterwards is left out on purpose. Read nothing outside this folder: no gym repository, no recordings, no other results. Do not guess what is being tested.

Write `main.labels.jsonl` and `heldout.labels.jsonl`, one line for each turn, in the same order:

- `id`
- `next`: what the thought says it will do next: `bash`, `add` (put something on its task list), `update` (change or finish a task on the list), `list` (look at the list), `reply` (answer or finish), `unclear` (not said)
- `list_thought`: `yes` if the thought itself speaks of making, using or keeping a task list or checklist, `no` otherwise. A numbered list of what the user wants is not that by itself.
- `parts`: `yes` if the thought spells out two or more parts or steps of the work, `no` otherwise
- `dropped`: `yes` if the thought speaks of recording or updating a task and then turns to something else before it ends, `no` otherwise
- `sure`: `yes` or `no`, whether another careful reader would give the same labels
- `quote`: at most 12 words from the thought that decided `next`; empty if unclear

Label `main` first, then `heldout`. An empty thought: `unclear`, the rest `no`. At the end check that every id occurs once, and write `notes.md`, at most 20 lines: hard cases, how you decided them, and anything odd. Start no other agents and run no models.
