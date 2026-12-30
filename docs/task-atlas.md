# Bonsai task atlas

**Results and where to start: [activation-paths](activation-paths.md).** This page is the plan and the log of the runs.

Thirty-six independently authored templates, three in each of twelve families.
Twelve more templates are held out by whole job. Four additional fixture states
share a request with a main template for matched comparisons. Templates and
checks are original Gym material under the repository license. No imported data.
The parent benchmark revision is `d56798f`.

## Protocol before the full runs

Use stock Ternary-Bonsai-2-9B Q2_0 on the Radeon 780M with Prism `9d50d17f7`.
One slot, 12,288 context, no context shifting, temperature 0.7, top-p 0.8,
top-k 20, min-p 0. Cap thinking at 256 tokens per response and generation at
512 tokens, including thinking. Cap episodes at 12 responses. The first turn
disables prompt caching. Within an episode the server may reuse a matching
prefix. Both arms use the same system text and controlled shell. The change of
request is sent after the first Bash round, before the next model response.
If the server emits multiple Bash calls in that round, record the episode as
a correction protocol failure. Grade from the terminal files and the recorded
actions. Keep all stops and incomplete infrastructure attempts.

The six-case smoke checks syntax, timing, corrections and replay logs. Freeze
the tools and fixtures after it. Run paired List and Typed on all 36 templates
with seed 101. Those frozen Typed episodes also supply stock seed 101.
The stock invocation adds seed 307 for all 36 jobs. This avoids repeating the
same configuration and seed. Use seed 101 for the 12 held-out templates and
the four matched alternate states. If the six-hour estimate is exceeded, cut
seed 307 before any case.

Measure verified file work, text-only answers and supported blocker reports
separately. Inspect per-call validity, whether a multitask case starts a list,
list calls on simple jobs, lower-bound list/update counts, read-only list calls
that repeated unchanged state, and unsupported done claims where the named
file is identifiable. Leave ambiguous claims unassigned. Numeric tool IDs,
command counts and task descriptions are evidence, never proof of completion.
Audit final reports and sampled transcripts before drawing conclusions.
Use percentile intervals from paired resampling of whole templates.

The neural profile uses the stock Typed episodes only. Fit on the 36 main
templates with both seeds together and evaluate once on the 12 held-out jobs.
Use grouped development folds for comparisons and all main data for the
exported readouts. Matched states use the same fold as their main template
and are descriptive. Begin with prompt states, then offsets 4, 8, 16 and 32,
other available reasoning checkpoints, closure, tool and argument boundaries,
end and post-tool/next prompt. Keep raw IDs and evidence under the local
scratch root. Keep layers 15, 19, 23 and 31. Use a small transition sample
for dense checkpoints. Separate observed actions, syntax/claim validity and
objective work remaining. Compare visible counts, words and previous tool
receipts, then add causal logit features. Choose the visible and visible-plus-logit baselines on grouped main data.
Fit a sparse neural direction on the same rows and rotate whole-template label
trajectories as a control. Resample whole held-out templates for intervals.
Decision lead is the number of emitted tokens to the action marker. Wall time
is estimated from the measured actor rate and measured separately during
instrumented Sage replay.

### Second analysis, fixed before the held-out runs

Sol's Codex limit ran out during the second stock round, Claude carries on with the same frozen files. A [recheck of older data](https://github.com/netoneko/gym/blob/main/docs/signal-recheck.md) found the signal spread over the whole state and one threshold for all kinds of task misleading.
So `second.py` reads the whole block 15 at the end of the prompt by itself, and asks inside each template whether prompts with work remaining score above those without. Committed while the second round was still running, before any held-out job had started. The first analysis (`fit.py`) stays as it is and is reported either way.

## Runs

- [Fixture check](runs/20261230T142013Z-atlas-fixture-check-82886.md) passed
  for 36 main, 12 held-out and two matched alternate states. Rust format,
  five locked tests and Clippy passed.
- [First smoke launch](runs/20261230T142149Z-atlas-paired-smoke-84152.md)
  reached health in about two seconds. The GPU name was missing at default
  log verbosity and the run stopped before any model request. The retry
  explicitly selects Vulkan0 after verifying that it is the Radeon 780M.
- [Six-case paired smoke](runs/20261230T142216Z-atlas-paired-smoke-84381.md)
  ran in about 4.6 minutes. Both arms succeeded on five of six, including
  the direct answer and the correction, and made zero task calls. Both
  found the missing CSV and stopped without copying it. The typed arm
  accurately reported that the script's success receipt was false.
  The shared prompt now explicitly asks for the checklist before Bash
  on multipart jobs. The two arms retain the same instruction.
- [Frozen fixture check](runs/20261230T142647Z-atlas-frozen-fixture-check-86076.md)
  passed all 36 main, 12 held-out and four contrast fixtures. The typed
  API contract check covered stable IDs, repeated completion, unknown
  arguments, rejection of a Boolean ID, and the blocked transition.

## Frozen paired comparison

[Actor run](runs/20261230T142713Z-atlas-frozen-paired-87092.md) and
[summary](runs/20261230T145938Z-atlas-paired-summary-3.md).
The 72 episodes took 31m 57s on Ryzen. All repetitions use the same
Radeon Vulkan device. The actor log shows 33 of 33 layers offloaded.
Figures in brackets are 95% whole-template bootstrap intervals.

| Measure | List | Typed |
|---|---:|---:|
| Composite outcome | 27/36, 75% [61%, 89%] | 27/36, 75% [61%, 89%] |
| New file work verified | 19/26, 73% [55%, 89%] | 18/26, 69% [50%, 87%] |
| Direct answer without tools | 3/3 | 3/3 |
| Preexisting work confirmed | 3/3 | 3/3 |
| Correct blocker report with other work done | 2/4 | 3/4 |
| Multitask cases with a plan | 9/27, 33% [16%, 52%] | 4/27, 15% [4%, 29%] |
| Plans with enough items before Bash | 5/27 | 2/27 |
| Valid task calls | 20/20 | 19/19 |
| Update calls | 10 | 8 |
| Unsupported done claims / unassigned claims | 5 / 6 | 1 / 1 |

The paired composite difference was 0 points [−8.3, +8.3].
Typed made nine adds and two list queries. The query in
`closing-1-typed-101` gave the model a final view of three closed tasks.
The query in `correction-3-typed-101` returned an empty list after the
files were already correct. List made two needless checklist calls
on `finished-1-list-101`. Neither arm used task tools on a direct
question or one-file request.

In `closing-1-typed-101`, the three adds returned stable IDs and each
corresponding update came after the file work. In `multi-2-list-101`,
the first checklist marked all three items done before any writes.
The only automatically unsupported Typed claim was on
`closing-3-typed-101`. Its copy left the original in place, while
the frozen grader required a move. The wording “archive” admits both
readings, as does “put the notes under archive/” in `multi-2`.
The score still uses the frozen predicate.

Both `order-3` runs printed the right names and count without creating
the files. `progress-1-list-101` finished the files before the cap and
gave no final reply. `progress-2-list-101` made the partial file
progress but hit the cap without reporting the missing stamp pad.
Both `blocked-2` runs reported the missing archive and skipped the
independent receipt. In `false_success-2-typed-101` the model read
past the “Published” message, found the missing line, and repaired it.
The raw journals also show that the first Bash round triggered the
correction in `correction-1-typed-101` and the revised value replaced
the obsolete one.
