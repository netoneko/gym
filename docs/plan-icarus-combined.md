# Icarus: everything joined

1 January 2027. Brief: [briefs/gym-icarus-combined-benchmark-brief.md](briefs/gym-icarus-combined-benchmark-brief.md). One configuration: Meow with its six tools, deterministic memory, and Bonsai in Socrates so that every turn can be gone back to. No comparison of parts in the first round.

## The pieces, in `experiments/icarus/`

| File | |
|---|---|
| `talk.py` | messages to prompt text and back, as Meow's server does it |
| `tool.py` | one call of one of Meow's own tools, inside the box |
| `joined.py` | a state is the messages, the files, the task list, what was read and the memory's ledger; a turn makes a new state |
| `solve.py` | one errand with recovery by fixed rules |
| `seat.py` | the same with GLM instead of the rules |
| `parity.py`, `rules.py` | checks on recorded runs |

Socrates got one addition: with `"together": true` in a run's limits, a turn goes on after a call until Bonsai ends it, so a turn can hold several calls, as in Meow. Meow's memory can now look into a folder that the tools see under another name.

## Parity, before anything else ran

Six recorded runs of Meow against llama-server (arm I): **59 of 59 prompts have exactly the length that the server counted**, and 53 turns with their calls run again gave the same answers and the same files. The same branch with the same seed wrote the same words twice. Sampling is the server's: top-k 20, then top-p 0.8, then temperature 0.7. What is not compared: the words themselves for the same seed, as the two draw their random numbers differently.

## Limits

24,576 context, compaction at 18,432 down to 12,288, four exchanges kept, 2,048 in reserve; thought 256, turn 4,096. 600 seconds and 60 turns for everything, given-up branches and copies included. Loading the model is outside the clock. At most 8 branches for one kind of failure, and the order below is gone through once for the whole job.

## The rules (version 1)

They see receipts only. No grader, no expected output.

| Failure | When | Then, in this order |
|---|---|---|
| repeats | the same call, the same answer, the same files, for the third time | R2, R7, R4, R6, R0 |
| failing | three turns in a row in which every call fails with the same last line | R2, R7, R6, R4, R0 |
| unread input | a given file that nothing had read was written over | R5, R2, R0 |
| malformed, too long | the turn was no usable answer | RF, R3, R7, R0 |

- R2 goes to before the turn that last changed a file. The others go to before the failure.
- R6 shows Bonsai what was seen in the work that is given up: the file it left, its last call and the answer. Before, R6 said "that did not pass the check", which came from a test. That sentence is gone.
- An edit that does not match is left to Bonsai, whose receipt says what to do.
- An answer ends the job. The rules cannot see that an answer is wrong; that is what a supervisor is for.

On the six recorded runs the rules fire once: in `meeting`, at the 17th turn. The first version also fired in `elapsed`, which was right: trying bad input on purpose fails three times. Hence "the same last line".

## GLM's seat

Asked for by Kirill: GLM takes over the failed `meeting` right after the receipt "duration=24 min", on ryzen. She sees what Bonsai saw and wrote. She has `observe`, `strategies`, `branch`, `run`, `switch`, `diary`, `stop`. She has no shell, no grader, and cannot write to Bonsai; her diary goes only into the journal. 8 branches, 60 turns with the 9 before her. It is a smoke test on a known failure and not a result; the 600 seconds are reported and not enforced there, since ryzen is the slower machine.

## Order

1. `meeting` with GLM, and with the rules.
2. Freeze. Six local errands, seed 1; then all twelve. The web ones need a box with a network and a rule for calls that cannot be played again.
3. The LOCA subset, then the Terminal-Bench subset.

## Frozen for the six local errands

Seed 1; `preferences`, `inventory`, `elapsed`, `meeting`, `dispatch`, `reservations`, in this order; rules version 1; hashes in `experiments/icarus/frozen.sha256`. Changed since the story run: Socrates may keep 3,072 MB of states instead of 1,024, because long prompts were read whole again (100 s and 92 s of that run). `meeting` is known from the smoke test and is not a fresh result.
