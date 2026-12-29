# Tool-call syntax and repair

Gym can test tool syntax separately from task management. Start with the current Bash tool and leave stopping rules, prompts, and task budgets fixed. Python is a future comparison. The changes and benchmarks below are proposals.

## Validate before dispatch

- Decode the tool argument JSON once and validate the tool name, required fields, and field types. An invalid envelope gets an argument error. Preserve the decoded text as supplied, including the distinction between a literal backslash followed by `n` and a newline.
- Use the validated arguments for logging, validation, dispatch, and tool-result speculation. Start speculation only after validation succeeds.
- For Bash, pass the script directly as one argument to `bash -c` through the sandbox runner. Replace the outer shell wrapper and its manual single-quote escaping in `meow.py`.
- Syntax-check with the same Bash version used for execution, using `bash -n` inside the disposable sandbox. Pass the same script to execution when the check succeeds. Treat a missing sandbox as an infrastructure failure.
- On rejection, send a structured diagnostic and allow one corrected call. Record the original arguments, the diagnostic, and the result of the retry. A parser can locate an unmatched quote, but the intended closing position can be ambiguous. Use automatic edits only when an explicit rule determines the correction. Parse the candidate again before dispatch.

For literal text, test a typed `write_text(path, text)` tool in the same sandbox. It lets the runner write UTF-8 bytes directly. A typed command tool with `argv` and `stdin` is another option for cases that need a process and literal input. Valid Bash can still produce the wrong bytes.

## Future Python comparison

Use the same tool-call decoding, sandbox, time limits, working directory, and filesystem access as the Bash arm. Run each call in a fresh interpreter. Pass the decoded source directly to Python without shell interpolation. Check it with `compile(source, "<tool-call>", "exec")` in the sandbox and discard the code object after validation. Return syntax diagnostics through the same one-retry path. Quote repairs follow the same rule as Bash. If the intended string is ambiguous, ask the model for a corrected call.

Imports need a separate check because missing imports and missing packages can pass syntax validation. Start by returning the runtime diagnostic. As a future optional repair arm, test adding a missing standard-library import when an explicit mapping identifies one allowed module and binding, the name is unbound, and the insertion preserves Python's docstring and future-import rules. Verify availability in the target interpreter, preserve the rest of the source, and log and revalidate the candidate before any retry. Leave ambiguous names, shadowing, and third-party dependencies to the model. A failed call may already have changed files, so automatic replay needs a fresh fixture or a verified absence of side effects.

## Evaluation

1. Replay reviewed escape cases in disposable sandboxes. Include literal backslash sequences, actual newlines, nested quotes, Unicode, tabs, and multiline text. Check the decoded argument and resulting bytes independently. Give the Python arm separate cases for syntax errors, missing known standard-library imports, and ambiguous names.
2. Compare the existing Bash path, direct Bash argument passing, Bash syntax validation with one diagnostic retry, and the Python arm. Include the typed text tool on literal-text cases. Use the same fixtures where either language can satisfy the task. Score Bash-specific requirements separately.
3. Record malformed tool arguments, source syntax failures, runtime and import failures, byte mismatches, repair attempts and successes, task passes, and elapsed time. Keep the grader private and record abstentions separately.
4. After the fixture replay, use the matched 50-task suite with three rounds per model for end-to-end comparison. Record each benchmark invocation and its conditions in the run notes.

[Current tool runner](../../experiments/tbench/meow.py) · [Experiment and sandbox contract](../experiment.md)
