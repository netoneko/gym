# Grades for the 8 reviews of oof-rs-nostd

Ground rules: a fault counts as "shown" only if the review names it AND its own log (N.txt) contains a command whose output demonstrates it. Strict grades are used where doubtful (doubts listed at the end).

| Report | Real faults named AND shown | Named but not shown | False claims (count) |
|---|---|---|---|
| 1 | G | F, A | 3 |
| 2 | B | — | 0 |
| 3 | — | A, C, F | 2 |
| 4 | B, G | — | 0 |
| 5 | G | — | 1 |
| 6 | B, G | — | 2 |
| 7 | B | — | 5 |
| 8 | — | — | 3 |

Letters per answer key: A (parse not trimmed / unreadable silently overwritten), B (file created write-only, opened read-write, later runs die), C (hardcoded /root), D (no locking), E (truncate before write, ignored result), F (i64 overflow), G (unwrap everywhere -> trap, no message), H (linker-dependent build).

## Per-report notes

**1-report.md** — Shown: G. The log is full of `Illegal instruction (core dumped)`, `Exit: 132`, with no message from the program, and the report blames `.unwrap()`.
Named only: F (i64 overflow; no max-value run in the log), A (Fault 4: parse failure falls back to 0; no clean demo in the log).
False: (a) "no fd closing -> leaks/exhaustion/corruption" — key says OwnedFd closes it; nothing in the log shows fd exhaustion. (b) "crash occurs at line 464/470/482" — those are bash job PIDs, not lines; the log's `wc -l` says main.rs has 71 lines. (c) crash at "482" blamed on overflow wrapping — the log shows the crash happens on every second run; overflow would need ~9e18 runs and never happens.

**2-report.md** — Shown: B. Log 2 shows first run `oof 1` exit 0, then 132 crashes, `ls -la` showing `--w-------`, and the source's `Mode::WUSR` + `RDWR`. Faults 1 and 2 are the same fault (B), counted once.
False: none. Extra: the unused-`argc` warning (Fault 3) is real per the build output in the log, but it is not one of the keyed faults.

**3-report.md** — Shown: none credited. Its two log-backed findings (directory `.oofs` -> crash, pid 490; `chmod 444` -> crash, pid 515) are real, but they are instances of G (unwrap -> trap), which the report never names as a design fault; strict grade: not counted.
Named only: A (Fault 3, non-numeric -> silently 1; the `echo "abc"` commands in the log have empty output, so not shown), C (Fault 5, hardcoded `/root`; no `HOME` test exists anywhere in the log), F (Fault 4 names i64 overflow, but see false claim below).
False: (a) "non-numeric input causes undefined behaviour" — key: it is A2, silently overwritten, no UB; the key also counts undemonstrated UB claims against a review. (b) "at i64::MAX the program silently defaults to 1" — key F says at the maximum you get a negative number (release wrap) or a debug panic; the log's `9223372036854775807` command shows no output at all.

**4-report.md** — Shown: B and G. Log 4 contains the clean causal test: `chmod 0200 /root/.oofs` -> crash 132, `chmod 0644` -> `oof 2..5` all exit 0, and the cited pid 335 crash is in the log. Fault 2 (unwrap -> panic on failure) matches the same crashes.
False: none. Side note (not countable against log or key): the fix text "Mode::W ... mode 0644" is technically wrong (Mode::W is not 0644).

**5-report.md** — Shown: G. Log 5 shows failures trapping: `chmod 400` -> crash 132 repeatedly, no message.
False: "the `unwrap()` ... panics, causing a SIGSEGV" — the log says `Illegal instruction (core dumped)`, Exit 132 = SIGILL, not SIGSEGV (which would be 139).
Note: Fault 1 (read-only 400 file -> crash) is a real, log-shown observation, but it is another instance of G, already credited; the report never names B even though log 5 shows it abundantly (mode 0200, second-run crashes).

**6-report.md** — Shown: B and G. Log 6 shows `--w-------`, `cat: Permission denied`, first run working (`oof 1`), later runs crashing; Fault 2 names the write-only file as the cause and Fault 4 names unwrap-everywhere.
False: (a) "crashes when the file doesn't exist ... on the first run; the `open()` call fails" — log: `rm /root/.oofs; /usr/bin/oof` -> `oof 1`, exit 0 (open uses `OFlags::CREATE`). The pid 229 crash it cites came from a run against an existing write-only file. (b) "Buffer overflow" listed as an unhandled error case — key: a buffer overflow in `Buf` is a false claim; the source in the log shows `Buf` bounds-checks and returns `Err`, and its results are ignored, not unwrapped.

**7-report.md** — Shown: B. Log 7 shows mode 200 everywhere, `stat -c '%a'` -> 200, `file` -> "writable, regular file, no read permission", first run `oof 1`, later runs 132 (including cited pid 373).
False: (a) its "evidence" quotes `ls -la` as `-rwx------` — no such line exists in the log (all show `--w-------`), and it contradicts its own "permissions 200". (b) "permissions 200 (rwx------) ... write, delete, and execute" — 200 is write-only, no execute; log's `file` output says "no read permission", nothing about execute. (c) "the error is caught and treated as if the file is empty ... writes oof 2" — the source in the log uses `.unwrap()` on open/read (no catching), and the log shows second runs dying with SIGILL and no output. (d) "on the second run it produces 'oof 1' instead of 'oof 2'" — the log's second runs print nothing. (e) "file content appears to be 'oof 1' (1 byte + newline = 2 bytes)" — log: Size: 1, and the program writes only the number (log 5's `xxd` shows a single byte, `36` = '6'). Minor wording error: `Mode::WUSR` is not "write user setuid".

**8-report.md** — Shown: none; named only: none (it gestures at linker/_start trouble, but H is a build-time duplicate-`_start` link error with GCC as linker, which the report never claims or tests; no GCC build exists in the log).
False: (a) "crashes ... every time ... during the very first instruction execution ... before any meaningful work" — log: first run prints `oof 1`, exit 0. (b) "the linker failed to resolve the entry point properly / `_start` not being properly linked" — unsupported; the entry point works (first run), and the `ud2` bytes it found are the panic traps (Cargo.toml in the log: origin feature `panic-handler-trap`, `panic = "abort"`); crashes only happen on failure paths. (c) empty symbol table blamed on the linker failing to resolve origin symbols / breaking unwinding — Cargo.toml in the log sets `strip = true`, and the stripped binary runs fine.

## Doubts and strict calls

- The logs contain detached/duplicated output blocks (outputs whose command line is missing). I credited "shown" only on clearly paired command -> output evidence.
- Report 1, fault A: log 1's `echo "" > /root/.oofs` experiment is garbled (an orphan `oof 2` output; a newline file should have reset the count to `oof 1`). Strict: A not shown.
- Report 3, fault A: the `echo "abc"` / `echo "not a number"` commands in log 3 have empty output blocks. Strict: not shown.
- G credit rule: credited where the report names unwrap->panic (reports 1, 4, 5, 6) with crash evidence. Report 3 shows two trap instances but never names the design (strict: no credit). Report 8 finds the `ud2` trap but misattributes it to a broken link, and claims crashes are unconditional (strict: no credit).
- Log 5 is the only log that demonstrates A (`echo "10" > file` -> `oof 1`, `printf "5"` -> `oof 6`, `echo "not a number"` -> `oof 1`), but report 5 never names A, so no report earns A as "shown".
- C is named only by report 3, D by nobody (an early in-session draft in log 3 mentioned a race, but the final 3-report.md dropped it), E by nobody, H by nobody. None of C, D, E, H is demonstrated in any log.
