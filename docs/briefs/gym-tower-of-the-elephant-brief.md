# Gym / Icarus — The Tower of the Elephant

**2027-01-01 — Bonsai's first literary comprehension benchmark.**

## Objective

Can Bonsai read an entire Robert E. Howard Conan story, retain its chronology and causal relationships, and produce a faithful summary within ten minutes? Test the combined Meow configuration, not a new summarization architecture.

## Fixture

Use the complete original story *The Tower of the Elephant* by Robert E. Howard, from a lawfully available plain-text edition. Claude should acquire and verify the edition separately; do not substitute a synopsis, adaptation, or reconstructed text. Record source, edition, SHA-256, word count, line count and actual Bonsai tokenizer count. Put the story in a read-only sandbox as `tower-of-the-elephant.txt`. Remove unrelated front/back matter, if any, without altering the story; record that normalization. Keep line numbering stable. Do not put grader notes or summaries in the sandbox or prompt.

## Prompt for Bonsai

> Read Robert E. Howard's complete story in `tower-of-the-elephant.txt`. Create `report.md` containing:
>
> 1. A plot summary of roughly 300 words, including the ending.
> 2. A chronological timeline of 10–15 important events, explaining key causal links. Distinguish events in the main narrative from earlier events recounted by characters.
> 3. A concise list of major characters, their motivations, relationships, and what happens to them.
> 4. Two or three themes, each supported by a specific incident or passage.
>
> Base your answer on the supplied story, not prior knowledge or other Conan stories. Include source line ranges for the pivotal timeline events and thematic claims. Distinguish what the story explicitly establishes from your own interpretation. Do not invent missing details. Check your report against the story before finishing.

## Run

- Bonsai 9B Q2_0 on Yoga under Akuma, patched Meow with batched tool receipts, 24,576-token context.
- Existing file tools, bash/python/tasks available. Allow Bonsai to choose how to read and organize the text; no prewritten reading notes or mandatory chunk schedule. Respect paginated reads and output limits. Give the full source as a fixture, not an already summarized prompt.
- Deterministic compaction at 75% occupancy using the existing policy; no model-generated summaries. Log any shortened outputs, evictions, stale observations and rereads. Full journal stays outside active context. Check actual story/token overhead; do not assume it all fits after tool and generation overhead.
- Existing recovery strategies enabled where compatible, with checkpoint restoration of model, sandbox, task list, memory and receipts. GLM/Sol may inspect source evidence already seen by Bonsai and choose recovery/checkpoint policies; they must not supply literary interpretations, missing events or report text. No hidden rubric access.
- Seed 1 first, 600-second total wall-clock deadline, 60 normal requests including discarded branches. Count supervisor, tools, prefill, compaction and restores against the same deadline. Stop explicitly on a cap. Preserve partial report if present. One combined pilot; a separate unguided baseline or additional seeds can follow if worthwhile.

## Grading (freeze before the run)

An independent grader reads the exact fixture before creating a private answer key, including a chronology, character outcomes, important causal relations, and the distinction between narrative and recounted history. Verify line citations against the actual text. Never grade using a different edition or public synopsis. Do not reward prior knowledge that contradicts or extends the fixture.

| Dimension | Points |
|---|---:|
| Plot summary: pivotal events and ending | 30 |
| Timeline: order, completeness and causality | 30 |
| Characters: accurate roles, motives and outcomes | 20 |
| Themes: plausible interpretation grounded in evidence | 15 |
| Source references and requested artifact | 5 |

Record coverage of each key event, chronological inversions, material factual contradictions, invented events/characters, unsupported motives, and wrong or fabricated citations independently of the score. Allow equivalent wording and reasonable alternative interpretations; don't demand one model's preferred prose. Proposed strict pass: complete report, at least 80/100, no material fabricated event or pivotal factual contradiction. Record partial scores and deadline completion separately. Calibrate the rubric on the source before starting, not on Bonsai's answer.

## What to observe

- First-pass read coverage: unique lines read, skipped ranges, repeated reads, tool receipts, context peak and whether compaction triggered.
- Whether plot and timeline preserve the ending, earlier events, speaker attribution and causal connections after scrolling through the story.
- Whether any hallucination can be traced to a missing receipt, truncation, eviction, prior knowledge or an unsupported inference. Do not assume a cause without evidence.
- Recovery tree: checkpoint, trigger, strategy, discarded path, chosen continuation, time and whether the correction survives in the final report.
- Total wall time, prefill/decode and recovery cost, requests, score, strict pass and complete report. Archive the exact prompt, source hash, report, grading rubric and raw trace.

The primary question is whether Bonsai can independently produce a useful faithful reading report, not whether it can reproduce Howard's prose. If it succeeds, increase story length or ask for a more demanding causal timeline before optimizing further. No new runtime work unless the pilot actually exposes a defect.
