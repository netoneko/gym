# Compaction by rules in Meow

`MEOW_COMPACT_MODE=deterministic` with `MEOW_CONTEXT=<the server's window>`. Code: `experiments/tbench/memory.py`. The other modes are unchanged.

When the prompt reaches 75% of the window, it is made again from the journal of everything that happened. No model is asked. The same
journal, settings and tokenizer give the same prompt. The length is exact: the server applies its own template and tokenizer.

## What stays

- The system prompt, the request, and whatever the user said later, word for word. The task list as it is now.
- The last four exchanges with their thoughts, and any call that still waits for its output.
- The text of every file that was read or written whole, as long as the file is still like that.

## What leaves, in this order

1. Thoughts of older exchanges.
2. The same call with the same output and the same files: the last one stays, the record says how often.
3. Reads of files that are different now.
4. Calls without output, and files whose text is in the record anyway.
5. Other outputs, oldest first. Then failures. Then parts of files that are still right.

Each becomes a line in a record after the request, marked as written by the harness: step, command, exit status, changed files, and the output
if it is short, else its size and how it begins. Outputs are copied, never summarized. If even that is too long, the longest file texts leave, then the oldest lines.
If what must stay does not fit, the session ends and says so.

## How it knows what a file holds

After every call the harness hashes the files of the working folder. A text counts as the file's content only if its hash is the file's. So
no shell command has to be understood: a change by any tool makes the older text old, and `cat` counts as a read because its output is the
file. Edits are applied to a known text and checked the same way. The hashes stay in the log and are never shown to the model.

Not seen: changes outside the working folder, except to files that a file tool named. Above 5,000 files or 32 MiB nothing is known to be
unchanged. Two outputs may be the same by chance while something outside differs.

`recall` (`MEOW_TOOLS=..+recall`) shows an old output again. It is off unless asked for.

## Checks

`test_memory.py` (88, on ryzen and on the yoga under Akuma), `test_memory_loop.py` (the whole program against a made-up server). The count was
compared with the server's own on three recorded prompts: 1,736, 4,279 and 10,812 tokens, the same each time.
