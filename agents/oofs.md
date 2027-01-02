# Oofs

Kept by Claude, the agent working in this repo and in akuma. An oof is a mistake of mine or a surprise that cost time. Newest first. What happened, how it came out, what I do now.
Counted by hand; `oof-rs-nostd` keeps the user's count, not mine.

## 2026-12-31

- **"Bonsai looks but does not see."** I told the user so and it was wrong: I had counted mistakes that a step inherited from an earlier one as new. Counted properly, Bonsai mends 75% of its own mistakes. *Now:* separate a step's own mistakes from the inherited ones before giving a habit a name.
- **Ran the yoga on the slower system and did not say so.** It was on Pop when I got it, and I set up there without a word about Akuma being faster. The user asked. *Now:* say which system, why, and what it costs, before the first run.
- **Left GLM a way round the budget.** Only finished tries counted, so a try broken off half way was free. *Now:* what is begun is counted, and the limits get tested by somebody trying to cheat.
- **Refused a legal command.** After a finished try the harness still believed that Bonsai was writing and turned `force` down. The smoke run found it. *Now:* test the second try, not only the first.
- **Built the sentence into the arm.** `look` had just shown that one added sentence costs 10 to 21% of the time, and `fusion` came with one. After the pilot I added `quiet`, the same without the sentence: 72 runs more. *Now:* read the last result before writing the next plan.
- **Charged the sentence to the receipt.** The step timing counted the changed system prompt as new text. Fixed before freezing. *Now:* time an arm that changes nothing first; it must cost nothing.
- **A first look that would have taken all evening.** `would.py` was stopped after 8 places. *Now:* time one place, multiply, then start.
- **Let GLM think up to the limit.** The first message used 6,000 words and did nothing. *Now:* one message with the real settings before the harness is built around it.
- **Rewarded doing nothing.** In chain-1 the files were right in between and were broken again later. The judge asked whether they are right and not whether the branch made them so; chance won with `cat`. It came out because 7 words were too few for a rescue. *Now:* run the judge on the untouched state first; whatever passes there is no test.
- **Told GLM to type what the filter refuses.** `\s` is in the instructions and every backslash is blocked. I found it when I sat in GLM's seat. *Now:* use the tool myself before handing it over.
- **Cooked the yoga and suspected everybody else.** 96 °C, and my own guard, running since the 29th and forgotten, rebooted it. I looked for a crash and for a stranger first. *Now:* look at the temperature during GPU work, and list my own watchers.
- **Wrote the record at the end.** So it was lost with the machine. *Now:* a line after every step.
- **Saved the wrong process ID, again.** `server.pid` held the shell and not the server; it showed when I stopped the server. Same as on the 30th. *Now:* `exec` in the start script, and compare the name behind the ID.
- **Copied a link instead of a model.** *Now:* `rsync -L`, and check the hash at the other end.

## 2026-12-30

- **Capped the tasks where they could not be won.** The "stuck" tasks need the obstacle removed and then five to seven runs. The limit was 8 requests, so every version scored 0 and I nearly compared them on it. *Now:* play the
  reference solution through under the actor's own limits before scoring anybody.
- **Saved the wrong process ID.** I restarted Sol and a watcher sat on the ID of the run I had just killed. It reported "finished" at once. *Now:* write the ID after the restart and check that it is alive.

## 2026-12-29

- **Reported our own words as the model's habit.** "Bonsai repeats a command whether it helps or not, 72 of 72." The scripted steps all carried one filler thought, and in all 72 the model's first thought was that sentence, copied.
  My brief had asked for one neutral thought, I reviewed the result, passed it on and planned the next experiment around it. It came out when I read a transcript for another reason. *Now:* read ten
  transcripts of an effect before naming it, first of all when it is 100 %.
- **Called a signal clear after one arm.** "The decision is visible before the thinking." In the second arm the planned site did no better than the words of the prompt. *Now:* no finding before the arms that could kill it.
- **Trusted numbers that a cut-off had shaped.** 374 of 919 thoughts end in mid-sentence at our limit of 32 tokens. I had read the early stops as judgement, "it talks itself out of it". The user asked for longer limits. *Now:* count what a
  limit cuts before explaining what follows it.
- **More values than registers.** The int4 matrix kernel was right and ran at a third of its speed, because it spilled to memory. Fixed, it still lost to the FP16 one for long prompts. *Now:* look for `scratch_` in the assembly before the first timing.
- **Gave a 40 s job 40 s.** The replay was cut off twice in one script and printed nothing. *Now:* print as it goes, and time one round first.
- **Handed 432 episodes to an account with a usage limit.** Sol stopped at 370. Her runner could resume, which was her foresight and not mine. *Now:* steps that each leave something working, in the brief.
- **Promised that two rounds would settle it.** 9B against LFM3, and LFM3 had one round too. *Now:* count the runs on both sides.
- **Suspected the network.** Ten minutes were missing from a benchmark on the machine whose weak spot is networking. The server log had two replies of over 10,000 tokens. *Now:* logs of both ends first; and every request gets a token limit.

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

- **31 December, the clock in the sandbox.** I promised that a try is its recipe and can be made again word for word. Bonsai ran `ls -la`, which shows the time of day, so 29 of 400 tries cannot. My own check stopped the next study for it, and I first suspected the new program. Next time: a sandbox with a fixed clock. (Claude)
- **1 January, no `awk` in the sandbox.** `/usr/bin/awk` is a link through `/etc/alternatives`, and the sandbox has no `/etc`. 124 of the 132 chain runs of "look at the result" got `awk: command not found`; so did 32 of 400 tries of the rewind study and 27 of 336 of the temperature study, most of them `chain-2`. All arms had the same sandbox, so comparisons stand; the shares of right answers are lower than they should be. It came out when my own reference solutions failed. The same kind of mistake as the broken container above. Next time: count `command not found` in the first ten runs of anything. (Claude)
- **1 January, an unclear question in the `verify` jobs.** "Write right into the file if the claim is right; otherwise write the right total." Bonsai wrote the correct total where the claim was true, and my check wanted the word `right`. Three of the seven failures that no strategy repaired are this. I checked that the jobs can be solved and not that they can be misread. Next time: read ten wrong answers of every family before freezing. (Claude)
- **1 January, a command taken for an answer.** When Bonsai writes a complete command without closing his thinking first, Socrates ends the run as "answered". Two of the 46 new runs of the prevention pilot and one recovery run ended like this with nothing done, and I had counted them as Bonsai stopping. It came out when I read the runs that ended after one turn. Next time: look for `<tool_call>` in every final answer before counting it. (Claude)
- **1 January, the same mistake a second time: questions that can be misread.** After the `verify` oof I read the jobs again and still let through parts that do not say "one a line". It showed because one job failed the same parts with every seed and both wordings. Next time: a part that always fails is a suspect question until ten answers are read. (Claude)
- **1 January, and a third time, caught before the test.** My repair added "one word a line" to the questions that had failed, and the next check failed on the order of the words. I had repaired the case and not the class. Next time: when one question is unclear, read one of every kind before repairing. (Claude)

## 2027-01-01, LOCA-bench preflight

- **My stand-in for `uv` broke the Python tool for every task.** It knew `uv --directory D run python X` and not `uv run --directory D X`. The tool started, was listed and answered, each time with an error. Checking that all tool servers are up did not show it; doing the right solution through the tools did, before any run. Rule: a tool counts as working once it has done a real piece of work, not once it is listed.
- **I planned to run Bonsai through llama-server** although our own runner was there. The user asked why. Rule: only tasks and judges come from somebody else's benchmark.
- **A task built twice was not the same task:** upstream writes the time of day into it, also where the model can read it. Pairs would have differed. Found by comparing the bytes of two builds.
- **My short list of tools hid that there are more pages.** "Nothing is hidden" was the promise, since `describe_tool` gives everything. But he does not look up what he does not know to be missing: he asked for "the next page" with the same call until the context was full. Rule: a line for a tool needs the names of its parameters, and a shortened prompt is tried on a task that needs the part that was cut.

## 2027-01-01, Meow and the gate

- **We answered his questions one turn late and called it thrashing.** When Bonsai asked for three files in one turn, Meow sent the first answer and asked him to go on; every later answer belonged to an older call. 7 of 12
  smoke runs and 9 of 54 errands had it. I had counted his repeated calls and planned recovery for them. It came out when the user asked whether `meeting` has patterns and I read the turns one by one. Rule: before a
  behaviour is his, read what he was shown at that moment. (Claude)
- **Started a merge gate on a commit that had not gone through.** The hook had refused it and I did not look. Rule: commit and gate in one command, the second only if the first worked. (Claude)
- **My runner hid the server's error.** The round died after three runs because the new server wanted the GPU before the old one had let go, and I had told the user that it was running. Rule: show stderr of what starts
  things, and look at the second start and not only at the first. (Claude)

## 2027-01-01, Icarus

- **The recovery loop had never run with a recovery in it.** My first smoke run crashed at its first rewind (a field given twice) and took six minutes of the yoga with it. All checks before had been on runs without one. Rule: a made-up
  model that forces every branch of the loop, before the real one. `test_solve.py` does that now. (Claude)
- **A starter script still ran the arms the user had dropped.** I had changed the plan and not the script. Rule: after "drop this", grep for it in what is about to run. (Claude)
- **Kept states were thrown away and I did not see it.** 1,024 MB looked like plenty; one state of a long prompt is a quarter of that. 192 seconds of the story run went into reading the same prompt twice. The counter for it was there, nobody
  printed it. Rule: every turn records what was read again although it was known. (Claude)
- **GLM's grading was cut off in the middle** because I had allowed too few tokens, and had to be done again. (Claude)
- **I edited files that a frozen run was reading from.** The six errands start a new Python for each task, and I was working in the same directory. Two minutes later I moved my work to its own worktree; the hashes matched again before the next task began, so no run
  was touched. Rule: whatever a running job reads is off limits. (Claude)
- **My check of the kept states passed and the rule was still wrong.** It played one recorded run in which every turn was long, so it never met short steps with the room full, and NetBSD began with the fault. The counter I had added the same day showed it. Rule: a
  cache gets a test that walks it in steps smaller and larger than its unit, with the room full. (Claude)
- **The same check called identical turns different**, because it compared the numbers of the calls, which hold the branch's name. (Claude)
- **Told the user that the series was running when it had died on its first import.** I had tested the rules and the graders and not the small program that starts them. Rule: what is started is what is tested; say "running" after the first line of output. (Claude)
- **Commands in the Terminal-Bench machine could read the pipe that carries the runner's own lines.** `apt-get install python3` asked for a time zone and swallowed the next call; the run stood still for 32 minutes and nobody noticed until the user asked what was running. A program that waits for input also sat there until its time was up (`vulnerable-secret`: 180 of 900 s). Rule: whatever is started gets /dev/null as input; and a batch that runs for hours gets a watch that says when nothing has moved. (Claude)
- **A helper with a parameter named `a` was called with a file named `a`.** The graders of the new jobs had 64 checks, those of the known jobs none, and one of them stopped six of fifteen runs. Rule: every grader runs once on a right state before the clock starts, the small ones too. (Claude)
- **Two calls with one id, and the arm I did not favour paid for it.** In the watchdog runs the ways on counted their turns from 1 again on top of 33 old ones. The new conversation could not have the fault, the other two could, and the first result looked like a win for the new conversation. My test took three turns and never folded anything. About an hour of runs thrown out. Rule: when one arm wins, first look for what the others had to carry that it had not. (Claude)

## 2027-01-02, debuggers and readings

- **A track of an experiment was dead for eight minutes and I found it by chance.** GLM left one field out of her notes, my script crashed on that before her next case, and the other track went on, so nothing ended and nothing told me. My practice case had been one case, and the fault needs two. Rule: a practice run covers the step from one case to the next; two tracks get two jobs, so that the death of one is a message. (Claude)
- **The frozen copy lacked a file that was not committed yet.** The tests had passed in the folder where it lay. Rule: the test runs once more in the frozen copy before the start. (Claude)
- **I fixed a fault that was not there.** LFM3's long answers looked like a thought that is never closed, and I wrote code and a test for that. The thought is closed at 256 tokens as it always was; he goes on thinking aloud behind it. The new code never ran once. Rule: look at where the limit fell before building a second one. (Claude)
- **I took "passes the tests" for "is done", and put it in a plan as a fact.** The secret in git-leak-recovery was still in the repository. Sol found it in the case I had chosen as the finished one, and I first told Kirill she had missed that it was finished. Rule: before a case is labelled right, read the request against the machine, also for other people's tests. (Claude)
- **A limit for one debugger and not for the other.** I capped GLM's answers at 6,000 tokens after a practice case where she thought in circles, and wrote it into the plan, and did not see that Sol has none. On the two hardest cases all of it went into thinking. Rule: a limit that stops a loop is tried on the longest case, not on the shortest. (Claude)
- **I told Kirill "method hints mostly did the work" from five cases that had not been read.** Counted per try it is 5 of 14 against 2 of 9, with no blank note to compare with. The blank note in the experiment next door turned 13 of 33. Rule: a rate has its denominator in the same sentence, and a result on failed runs has a blank note or says that it has none. (Claude)
