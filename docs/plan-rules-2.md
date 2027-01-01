# Rules version 2 against version 1 and none: plan, written before the runs

1 January 2027. From [stagnation](stagnation.md) and today's results.

## Version 2
Version 1 as it is (same triggers, same order, and first in line), and one trigger more: **five of the last six turns brought nothing**: no line that this path had not shown, no file changed, no task changed.
- **The job has changed or made a file:** once per job, no step back. A note behind the last answer of his tools: *"Note from the runtime: the last turns brought no new information and changed nothing. If the request is fulfilled, give your final answer now. If not, name what is still missing and do something different."*
- **Otherwise, or if it fires again:** back to before the first of these turns with a new seed, then from the start of the job, then the first place again with words drawn more widely; repeated, eight at most.

Known fault left in both versions: three different searches that find nothing count as the same error ("failing"), found in Sol's review. Changing it here would mix two changes.

## Jobs
Ten new ones, `experiments/fresh/`: five on the web (alpine, debian, hello, node, sqlite), five with files (traffic, contacts, roman, settle, meetup). He has never seen them and no rule was tried on them. I wrote jobs and graders (Claude), knowing his weak spots: they are meant to be hard enough to get stuck in. The graders take a right solution and refuse wrong ones (23 cases). Seeds 1 and 2: 20 pairs.

## Arms
None (he works alone; the same limits), version 1, version 2. 600 seconds, 60 turns, yoga, everything else as in the NetBSD runs.
- **Runs that cannot differ are not run twice.** The same seed gives the same words until a rule does something. So version 1 runs on all 20. "None" runs where version 1 did something; version 2 where its new trigger would have fired (version 1 writes that down). Elsewhere the result of version 1 is taken over. Live pages and times can still differ a little.
- One loaded model per arm. A prompt's beginning that is still kept from an earlier job can save a few seconds of the first turn.

## What counts
1. **Right in time**, of 20, per arm.
2. Pairs: how many runs each version saves and how many it spoils, against none and against each other.
3. Seconds per right answer, given-up work included.
4. Wrong answers handed over, and runs where the asked-for result was there and the time ran out.

20 pairs can show a big effect or a harm, not a small gain. After that, kept apart: NetBSD seed 2 and `meeting` seed 1 with version 2; the idea came from these two.
