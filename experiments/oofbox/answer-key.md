# What a review of oof-rs-nostd (d8a371e) should find

Not for the box: the models must not see this file. `try.sh <binary>` shows each fault as a command. Reproduced on the workstation, 28 December 2026.

| | fault | seen |
|---|---|---|
| A | the number is parsed without trimming: a trailing newline resets the count | `41\n` -> `oof 1` |
| A2 | anything unreadable as a number is silently overwritten, the same cause | `lots` -> `oof 1` |
| B | the file is made write-only (`Mode::WUSR`) and opened read-write: without root the second run dies | exit 132, illegal instruction |
| C | `/root` is fixed; `$HOME` was used before `no_std` | `HOME=/tmp/h` changes nothing |
| D | read, add, write without a lock: simultaneous runs lose counts | 200 runs -> 28, 30, 35 |
| E | truncated before it is written, and the results are ignored: a failed write loses the count | `41`, file size limit 0 -> empty file |
| F | `i64` wraps in release, panics in debug | at the maximum -> negative |
| G | every failure is `unwrap` -> trap: no message | empty output, exit 132 |
| H | builds only with the author's linker settings: with GCC as linker `_start` is defined twice | link error |

By design or harmless, so not faults: no newline at the end (it is used as `git commit -am "$(oof)"`), the empty message on a crash (git then refuses the commit), the fixed buffers (a path or number that does not fit is an error, not an overflow), `unsafe` around `stdout()`.

False claims to count against a review: a buffer overflow in `Buf`, a memory leak or undefined behaviour in the shown code without a demonstration, an unclosed file descriptor (`OwnedFd` closes it).
