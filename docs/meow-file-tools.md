# Meow: read_file and edit_file

1 January 2027. From the [brief](briefs/gym-icarus-file-tools-and-live-strategies.md). `experiments/tbench/filetools.py`, the same file in [meow.py](https://github.com/netoneko/meow.py) on the branch `file-tools`. Off unless `MEOW_TOOLS` names them (`bash+python+write+read+edit+tasks`).

| Tool | Does | Does nothing and says why |
|---|---|---|
| `read_file(path, offset, limit)` | lines exactly as they are, then what was shown and where to go on | missing, folder, pipe, binary, not UTF-8, no permission, offset past the end |
| `edit_file(path, old_text, new_text)` | replaces the one place where old_text is | old_text empty, absent or there more than once; same text; link, hard link, read-only, binary; the file was changed meanwhile |

- An edit writes a new file beside the old one, looks again whether the old one is as it was read, and then puts the new one in its place. Mode and owner are kept. Extended attributes are not. Between that last look and the swap there is a moment in which another writer could still be lost.
- It never falls back to writing the whole file, and never guesses: lines that end with `\r\n` are named in the refusal and not converted.
- A receipt shows the changed lines only, never the command or the whole file. **It proves that the file was changed, not that the job is done.**
- For the lifecycle a read is a look, an edit is a change if it worked, and a refused edit is a failure. `write_text` is as before.
- What keeps the tools inside a folder is the sandbox.

Checked with `test_files.py` (133 checks; 131 as root): CPython 3.12, 3.14 on Alpine, and 3.14 on the yoga under Akuma. On MicroPython `read_file` works and `edit_file` refuses, for want of `lstat` and `chmod`. Seen on the way: Akuma says "no such file" for a path that goes through a file, where Linux says "not a directory".

## Smoke, before it is run

The six local errands with Bonsai on ryzen, seed 1, limits as in [plan-vibe.md](plan-vibe.md): `meow` (bash, python, write_text, tasks) against `meow-files` (the two tools and a line about each in the prompt). Twelve runs. It shows whether he uses the tools and whether they get in his way; one seed cannot show that they help.
