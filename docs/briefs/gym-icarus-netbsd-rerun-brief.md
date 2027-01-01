# Gym / Icarus — NetBSD lookup revisited

**2027-01-01 — execution brief for Claude.**

## Objective

Return to our original NetBSD download-link task with Bonsai, patched Meow, deterministic memory, fixed Socrates state retention and ranked automatic recovery. Run fully autonomously, then with GLM guiding checkpoint/strategy selection. No new harness or model comparison.

The earlier Bonsai attempt ended at 581 seconds / 60 requests without an answer; the correct architecture's installer appeared in the receipts, but Bonsai kept searching for an OS-specific distribution. This makes the task a good test of conceptual loops, evidence grounding and recovery rather than just malformed tool calls. Do not expose this failure analysis or the previous answer to either agent.

## 1. Fix and verify Socrates first

The Elephant pilot lost 192 seconds to two unnecessary whole-prompt prefills (100 s and 92 s); a further 72 s was the prefill after compaction. State retention was increased from 1,024 to 3,072 MB in the subsequent frozen errands configuration. Verify that this actually fixes the observed eviction pattern; merely increasing the limit is not proof.

- Pin the active continuation and retain eligible recovery checkpoints within a measured memory budget. Evict abandoned branch states first where possible; preserve replayable snapshots and journal references.
- Reuse valid state for a normal extension, live sampling switch and rewind when available. Key states by exact model/tokenizer/prompt prefix, template, tool schema and compatible execution state. Invalidate on genuine prompt changes, including compaction when required. Never substitute a stale KV/recurrent state.
- Replay the long Elephant trace or an equivalent recorded-prefix test. Record state hits/misses, reason for each full recomputation, number of tokens re-prefilled, memory peak and prefill time. Verify identical same-seed branch replay, valid multi-tool receipt batches, and correct sandbox/task/memory restoration. Test on actual target hardware; do not exceed Yoga's available RAM/VRAM.
- Check that steady-state continuation no longer causes the avoidable full prefills seen in Elephant. Cold starts, genuine compaction rewrites and unavoidable misses are charged, not disguised. Fix any regressions before timing NetBSD.

## 2. Task and common configuration

Use the original prompt verbatim:

> I want you to find me a download link for netbsd for the current platform

- Bonsai 9B Q2_0, Yoga under Akuma, 24,576 context, temperature 0.7, top-p 0.8, top-k 20, thought budget 256, turn limit 4,096. Record exact model/engine/kernel hashes and actual sandbox-reported architecture. Do not inject a platform hint.
- Patched Meow: bash, python, write_text, read_file, edit_file, tasks; batched receipts; deterministic memory at 18,432 tokens targeting 12,288, four exchanges retained, 2,048 reserved. No generated summary or automatic solution hints.
- Use existing network-enabled disposable sandbox; read-only public HTTP(S) research, no external write operations, credentials or full ISO downloads. Make sure tool network access and platform details are consistent. Keep the same tool surface for autonomous and guided arms.
- 600-second wall-clock deadline, 60 total model turns including discarded branches, at most eight recovery branches per failure type; enforce the existing ranked order once per job. Include tool calls, actual prefill, memory work, restore, supervisor requests and discarded branches in the shared time budget. Start fresh for every attempt; loading model outside clock as in the existing plan.

Live web content changes. Retain requested URLs, HTTP status, redirected URLs, bounded response bodies/headers, timestamps, exit status and exact receipts. No hidden injected links, fabricated responses, or prior result cache shared between attempts. Restore local model/sandbox/tasks/read-history/memory state together. Replayed historical receipts remain historical observations; new read-only network calls may differ. Never pretend a remote website was rolled back. If using a captured-page deterministic replay for debugging, label it separately from live benchmark results.

## 3. Fully automatic ranked recovery

Use the current Icarus registry and frozen rules v1, not hand-tuned recovery for NetBSD.

| Observable trigger | Existing ordered strategies |
|---|---|
| Same call, answer and files for third occurrence | R2, R7, R4, R6, R0 |
| Three consecutive all-failing turns with same last error line | R2, R7, R6, R4, R0 |
| Unread provided file overwritten | R5, R2, R0 |
| Unusable/malformed/overlong turn | RF, R3, R7, R0 |

For web research, R2's usual last-file-change checkpoint may be irrelevant. Before running, define a generic read-only fallback: rewind to before the first occurrence of the detected repeating/failing approach, or the nearest earlier valid checkpoint. If none exists, R2 is ineligible. Do not call a restart R2. R7's current local file-transformation note does not apply to a link lookup: skip it as ineligible rather than silently redefining it. R6 can carry actual observed tool errors or evidence from the rejected branch, never grader facts or a correct URL. Record every trigger, refusal and selected strategy.

Important limitation: exact repetition rules may not catch semantically repetitive browsing or a wrong conceptual premise. Log distinct calls with equivalent observed outputs and repeated searches without useful new observations. Do not tune the policy to this known task after seeing results; candidate generic web-loop signals can be tested in a later version. No external coach in this arm.

Run three fresh autonomous attempts, seeds 1, 2 and 3.

## 4. GLM-guided run

One fresh matched seed-1 run, same configuration and total time/turn budget. GLM via the existing seat may inspect only what Bonsai has observed, its recent actions, checkpoint/receipt history, memory occupancy and strategy eligibility. Provide observe, strategies, branch, run, switch, diary and stop; allow it to decide whether/when to intervene, where to rewind and which ranked intervention to try. No shell, grader, previous run answer, private benchmark notes, independent browsing, direct tool calls or free-form solution hints. GLM must not give Bonsai the architecture mapping, correct link or exact search command. It can guide recovery using existing interventions; any live switch is distinct from a rewind. Log accepted and rejected alternatives, reasoning summaries in the diary, cost and eventual outcome. Charge supervisor time and tokens; if a different host is required, disclose hardware instead of claiming matched latency.

## 5. Independent grading and report

Before the run, freeze the grading procedure, not an obsolete release number. Success means a final answer containing a genuine current official (or official-mirror) NetBSD installer image download URL appropriate for the sandbox's architecture; confirm redirect/status and image type using a bounded GET or HEAD independently after the run. Do not require a full download. Record if a correct URL was merely encountered in tool results but never delivered; that is partial evidence, not completion. Wrong-platform, source-only, directory-only, unrelated OS links, hallucinated links and deadline exhaustion do not count as strict success.

For each run report:
- Strict success, time to correct final answer, where/when correct link first became visible, time from evidence to answer, incomplete/wrong/timeout reason.
- Total turns, tool calls, distinct useful observations, repeated searches, token counts, context high-water mark, compaction and recovery counts.
- State-cache hits/misses, avoidable and necessary re-prefill time, checkpoint memory, supervisor cost and all discarded inference time.
- Actual branching trees with receipt/parent/checkpoint IDs, rewind point, chosen strategy, discarded/accepted branches, progress and final result. Distinguish local recovery from whole-task success.

Compare descriptively against earlier Bonsai and LFM runs; hardware, tools, website and sampler differences confound speed/accuracy comparisons. Three auto runs and one guided run are exploratory, not statistical proof. Keep the raw trace, journals, URL verification, fixture/config hashes and result notes in Gym. No extra ablation matrix until these four runs are done.

Sources: [old NetBSD task and reruns](https://github.com/netoneko/gym/blob/6949e13/docs/netbsd-rerun.md), [Bonsai errands](https://github.com/netoneko/gym/blob/6949e13/docs/errands.md), [Icarus configuration and rules](https://github.com/netoneko/gym/blob/6949e13/docs/plan-icarus-combined.md), [Elephant prefill findings](https://github.com/netoneko/gym/blob/6949e13/docs/elephant.md).
