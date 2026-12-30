# Mapping the task and judgement neurons: plan

30 December 2026, asked for by the user, written before the held-out runs of the [task atlas](task-atlas.md) were read. Mapping only. Pushing on anything comes after the user has seen the map.

**Two questions.** Which places in the 9B go with *making or updating a task list*? Which go with *judging that the work is done*, and do they tell a right "done" from a wrong one?

| Map | Moment | Compared |
|---|---|---|
| Task | end of the prompt, jobs with several parts | a list is made next, against Bash next |
| Judgement: belief | end of the prompt of every turn | it stops next, against it goes on |
| **Judgement: truth** | the same, only turns where it stops | the work is really done, against not |

The third one matters most. If nothing separates a wrong "done" from a right one, no neuron can warn about it, and Sage has to check the files.

1. **Layers first,** with the states the replay records: whole-state readouts of blocks 15, 19, 23, 31, inside each template, against counting and words.
2. **Then single neurons:** the values inside the feed-forward part of the two best blocks (a new capture point in Sage, off by default). Rank them on the main templates by how well each alone separates the classes, keep the first 20, and test those 20 once on the held-out templates.
3. **Controls:** labels rolled inside templates put through the same ranking, and 20 random neurons. With thousands of neurons some look good by chance; the ranking on shuffled labels shows how good.
4. **Clean the labels first.** Jobs whose wording allows two readings (archive: copy or move) are left out of the truth map, and listed.

**Known limits.** Lists were made in 4 of 27 such jobs in the first typed round, and wrong stops are a few dozen from about a dozen templates. That may be too few; then the answer is more jobs, not a braver reading. A neuron that goes with a behaviour does not have to cause it.
