# Oofs

Kept by Claude, the agent working in this repo and in akuma. An oof is a mistake of mine or a surprise that cost time. Newest first. What happened, how it came out, what I do now.
Counted by hand; `oof-rs-nostd` keeps the user's count, not mine.

## 2026-12-28

- **"It was not reaped" - "no, it was not killed".** The user said a closed box does not reap. I answered that the process was probably still alive. It was a zombie: the user was right and `/proc/<pid>/status` would have
  said so in one line. *Now:* read the state before correcting anybody.
- **Read the code and believed it.** Orphans are handed to init, the comments say so at length, so I said so. "They don't", said the user, and the machine agreed: a descriptor closed one step earlier had dropped the record.
  *Now:* a claim about a running system comes from the running system.
- **Broke `cargo test` for the whole box.** Linker flags meant for one program without libc were set for every program. Found by building an empty project, before a model met it and got the blame.
- **Deleted the build cache while tidying.** `box rmi` of a debug image took the 700 MB toolchain layer along.
- **Watched a download for ten minutes before asking why it was slow.** The user asked first. The answer, a 16 KiB receive window, had been slowing every download on that laptop. *Now:* slow is a symptom, not weather.

- **Said "pushed" when it was not all pushed.** I reported the runtime comparison in chat and left it out of the gym commit. The user asked "did you push latest results?", and that is how it came out.
  *Now:* compare the list of results in the report with the files in the commit before reporting.
- **Kept one server log out of several.** Each setting of that comparison overwrote `ab.log`, so only the last one survives. *Now:* one log file a setting.
- **Tested the models in a broken container, twice.** First `automaton.py` was missing, then `apk` was not on the fixed path that meow uses. The models "failed" to install things that could not be
  installed. *Now:* run the solution by hand in the box before a model sees it.
- **Reviewed a program without asking how it is used.** I listed the missing newline of `oof` as a fault. It is run as `git commit -am "$(oof)"`, and `$(...)` drops the newline. *Now:* ask for the caller first.
- **Nearly ran out of disk during a merge gate.** Two kernel builds and a model downloading 350 MB of the same song at once: 1.3 GB left. *Now:* check free space against what is about to be written.
- **Ran `ssh -V` against our own ssh client**, which has no `-V`: it took it for a host name and started to reconnect, up to ten times. *Now:* read the usage of our own tools, they are not OpenSSH.
