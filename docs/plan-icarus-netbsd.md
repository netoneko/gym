# The NetBSD lookup again, with everything joined: plan, written before the runs

Brief: [gym-icarus-netbsd-rerun-brief.md](briefs/gym-icarus-netbsd-rerun-brief.md). Three runs on his own (seeds 1, 2, 3), then one with GLM in the seat (seed 1). 600 seconds, 60 turns, given-up branches and GLM's own time included. The prompt is the old one, word for word.

## First: states that are not thrown away
- Socrates keeps up to 3,072 MB of states instead of 1,024. When that is full, states that do not lead to the text being read now go first. Of the rest, the one goes that saves the least reading for its size, so that short ones and a spread over the whole text stay for going back. (The first version threw out the least recently used; the check found 1,023 tokens read twice after compaction. Changed before any NetBSD run.) The newest always stays: before, it was thrown out itself when states in use left no room.
- `experiments/icarus/reuse_check.py` plays the recorded Elephant run again on the yoga, turn by turn with its seeds, then goes back to earlier places. NetBSD starts only if his words and the tools' answers are the same as recorded and nothing is read twice on the way forward; going back may read something again, and how much is written down. Reading after compaction is real work and stays in the time.
- Each turn now records why it had to read, how much an earlier prompt of the run already had, and what was read again all the same.

## Same as the local errands
Bonsai 2 9B Q2_0 on the yoga under Akuma, GPU; 24,576 tokens; temperature 0.7, top-p 0.8, top-k 20; 256 thinking tokens, 4,096 a turn; the six Meow tools; memory moved out at 18,432 down to 12,288, four exchanges, 2,048 reserve. Hashes: `experiments/netbsd/frozen.sha256`.

## Different, because this job is on the web
- **The sandbox runs on the workstation**, as in all Icarus runs; both machines are x86_64. What `uname` says there is what he can find out. No hint about it is given.
- **System text**: that of the errands, with "There is no network" replaced by "The network is available". Nothing else. It is not the text of the earlier NetBSD runs.
- **Network** (`net.py`): the box has none of its own. Names are resolved and connections to ports 80 and 443 passed on, only to public addresses; 20 MB per connection, so no whole images. TLS is not opened, so it cannot tell a GET from a POST: nothing stops an outside write but that he has no credentials. `curl` and Python write down address, status, redirect and type; other programs leave only host and bytes. Bodies are kept as far as the tools printed them.
- **Going back** restores files, tasks, memory and what was read. Websites are not rolled back: old answers stay as seen, new requests are live. The journal keeps both.
- **Rules version 1**, same triggers and order. R7 is left out (its note is about files). R2 goes to before the first occurrence of what repeats or fails, and is left out if that is the start of the job, since that is R0. Both are recorded as refused. At most eight tries per kind.

**Expected weakness:** he tends to loop by rewording, and exact repeats do not catch that. Repeated searches with nothing new are counted afterwards; the rules are not changed for it.

## With GLM
GLM sees what he saw and wrote, the checkpoints, the room left and the seconds left. GLM can go back, choose a strategy, switch sampling or let him work; no shell, no web, no grader, no earlier result, no way to write to him. It thinks on the same clock, over its own API.

## Grading, from outside
`experiments/netbsd/check.py`, written before the runs: the first installer image that the final answer names must be official or on a listed mirror, for the sandbox's architecture, the newest point release of one of the two newest majors, and work now. Seen in a tool's answer but never delivered is counted apart and is no success.

Four runs are an exploration. Earlier runs had other tools, sampling, machines and pages: compared in words only.

## Added after the four runs, before this one: GLM with seed 2

The user asked for it after seeing that seed 2 fails alone. So it is chosen because it fails, and comes after looking: an extra run, not a fifth of the series. Everything as for GLM's first run but the seed, and the corrected rule for kept states (`e231c9fcaa2002d38aaaf91824340d90`), which saves some reading and changes no words. GLM is not told that this seed failed, or how.
