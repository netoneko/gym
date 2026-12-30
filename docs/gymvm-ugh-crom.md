# GymVM: fear and loathing in the optimization pipeline
**Follow-up research brief — 30 December 2026**

> We had a yoga, a ryzen, a couple of on-chip gpus and all sort of little models and little understanding of execution environment. Things were bound to get out of hand. The only thing that really worried me was speculative execution. There is nothing in the world more helpless and irresponsible and depraved than a man in the depths of optimization binge. And I knew we'd get into that rotten stuff pretty soon.

— Kirill Maksimov, adapting Hunter S. Thompson, *Fear and Loathing in Las Vegas* (1971), opening drug-inventory/ether passage. Preserved verbatim, including capitalization and grammar.

Companion to the GymVM Specter/Diogenes brief. This is a follow-up for future work, not authorization to start runs.

## 1. Update: intention formation, not just intention execution

Profiler branch at `6a879ad9c64bb410961bf91e6455c36a9bd587fd`: 84 recorded typed-tool jobs, 454 reasoning turns. A blinded evaluator labelled thoughts without observing subsequent actions or probe scores. This was a single evaluator, uncertain in 45 cases.

- 443 of 444 thoughts that named a next action agreed with the first actual action.
- All 63 multipart opening thoughts identified the parts; only nine mentioned a checklist. Eight of those nine made one, compared with two of the other 54.
- The system prompt already instructed the model to create and update a checklist for multipart work.
- The existing reader distinguishes ADD versus Bash strongly at the thought boundary (AUC 0.96), but ADD was never the strongest among its six classes at that point in the 53 opening turns where no checklist was made.
- The reader did not generalize at the prompt boundary (it selected UPDATE for all multipart opening turns, including successful checklist jobs). An unobserved plan at that stage remains unknown, not disproved.

Split Specter research into intent formation and intent recovery. The former is the more promising direction for task management on current evidence. Neither has a validated causal intervention yet.

Proposed comparison: matched long-job families with natural reasoning, targeted task-planning reminder, and a deterministic runtime-initialized task list. Distinguish the last intervention from steering: it is an architectural control, not a neural discovery. Compare equally seeded branches and independently grade outcomes. Introduce causal interventions only after establishing suitable early-stage probes, controls, and out-of-distribution behavior.

The branch also adds a reusable reader format with an abstention floor, intent tracking (including failure), and Socrates multi-action simulation over private task state. `run all` is bounded to 12 turns; context exhaustion is currently an error, not a generational recovery mechanism. These changes were inspected but not independently tested in this review.

## 2. UGH: development workload

Use *The UNIX-HATERS Handbook* as a tractable first long-running task. Email-style contributions and editorial framing supply naturally bounded reading units, with authorship, dates, technical categories, competing opinions and primary evidence.

Source: https://web.mit.edu/~simsong/www/ugh.pdf (free author-distributed PDF; still copyrighted, not public domain). Verify reuse terms before redistributing a corpus or derivative dataset; alternatively provide a download recipe and checksum.

Measured on the downloaded PDF:

- 3,639,172 bytes, 360 pages.
- 579,240 bytes of extracted plain text; 94,923 words.
- Approximately 145,000 tokens (estimate, not measured with Bonsai's tokenizer).
- 120 heuristic email header groups, producing 121 inter-header blocks including editorial prose. Not a validated number of letters.
- Estimated median block 628 tokens, 90th percentile 3,257, maximum 8,154.
- Capping blocks at 4,000 source tokens yields 131 reading operations in the simulation.

SHA-256 PDF: `ff9c923728d9653e4babdec3b05731543054f932241f267df6232d7a7e1e68ba`.

Give the model the source and ordinary tools (including bounded file reads, programming and external task store), not a ready-made index, evidence database or finished answers. Allow it to build its own reading infrastructure within its budget. Require a structured summary, attributed complaint taxonomy, documented chronology, and page-level provenance. Freeze an independent grading rubric and provide a mechanically checkable subset of required facts. Distinguish factual assertions from authors' opinions. Use novel evidence checks to reduce the benefit of memorized training material; score fabricated or unsupported citations.

### Cost model, not a benchmark result

At an approximately 12K context budget, reserve 1,800 tokens for instructions/task metadata, collect at 10,500, and allow 180 output-note tokens plus 100 tool-overhead tokens per reading operation. A simulation retaining 1,000 tokens after collection produces 27 collections.

Illustrative Ryzen assumptions: 28.4 decode tokens/s, 1,125 prefill tokens/s, 41 seconds per generated compaction (from prior observations, not a matched UGH measurement).

| Configuration | Estimated Ryzen time |
| --- | ---: |
| Discard/rebuild without generated summary | 16.8 min |
| Deterministic reclamation, retained external notes | 17.3 min |
| Generated summary, retain 1K | 35.8 min |
| Generated summary, retain 2K | 39.1 min |

These estimates assume efficient cache reuse, no extra reasoning loops, no avoidable rereads and no substantial software construction. The deterministic scenario assumes cheap reclamation, not proven equivalent retention. Yoga/Akuma completed a short Socrates decision in 1.4s vs 2s on Ryzen, suggesting a potential speed advantage; measure matched long workloads before extrapolating. Profile installation, reading, summarization, tool overhead, cache invalidation, actual compaction, energy and correctness separately.

## 3. CROM: major milestone workload

CROM — Context Retention and Operational Memory — the authorized original Conan corpus. Verify the edition and applicable public-domain or permission status, and pin its contents. Fix a 12K context and compute budget, no frontier-model assistance during benchmark execution, and independently grade evidence.

- CROM I: inventory and summarize the stories using software the model creates as necessary.
- CROM II: build a story/event timeline using the artifacts from I, without a fresh full-corpus context. Separate publication order and fictional chronology.
- CROM III: reconcile ambiguous or contradictory evidence and revise conclusions.

Evaluate the model's ability to develop indexing, search and persistent state tools, not only its prose. Count software construction against the same budget. Distinguish verified progress from tool volume. Gradually simulate research through local source files, searchable corpus, local web facade, then live web. Keep evidence and grading constant where possible.

The original NetBSD benchmark remains the primary regression target; UGH is a tractable development workload, CROM is an aspirational long-run milestone, and Quentin's Clojure blog is the eventual systems demonstration. Recover the original NetBSD settings and result before making comparative claims.

## 4. Generational memory and resource pressure

Use UGH to validate working-set reclamation before CROM. Keep task/evidence roots, unresolved questions and exact source provenance. Compare generated summaries against cheap deterministic reclamation under equivalent grading. Distinguish oversized tool output/context exhaustion, cache exhaustion and host/device allocation failure. Test bounded response parsing, promotion, eviction, replay, resume and OOM recovery. Do not fabricate summaries, truncate evidence silently, or discard shared branch state while reachable.

Track successful work per token and joule, missed and unnecessary interventions, speculative cache hits, collection counts, retention and rereading, deoptimization, peak memory, and completion time. Compare stock, memory-only, intent-only, and combined configurations under matched budgets.

Hardware scope: Yoga and Ryzen. The trashcan PC is reserved for Quentin and is explicitly off limits. A Spark may become available later, but is not a dependency. Keep research offline/local where possible, with all actual external tool effects committed only by selected branches.

## 5. Prior art and conceptual influences

Technical: Java/HotSpot, generational collectors, DTrace, ZFS and Zones, branch prediction and guarded speculative execution, Hadoop/MapReduce and Presto, Unix execution boundaries. These are design analogies, not claims of technical novelty.

Aesthetic and philosophical: Socrates, Diogenes, Mondrian (segmentation), Pollock (distributed representation), and **Hunter S. Thompson — gonzo runtime engineering, optimization excess, and a warning against enthusiasm outrunning evidence**. Thompson's literary influence belongs in the brief as an epigraph and conceptual prior art, not as technical evidence. Do not compact away the aesthetics.

## References

- Previous GymVM brief: https://github.com/netoneko/gym/blob/6a879ad9c64bb410961bf91e6455c36a9bd587fd/docs/gymvm-brief.md
- Latest long-job report: https://github.com/netoneko/gym/blob/6a879ad9c64bb410961bf91e6455c36a9bd587fd/docs/profiler.md#7-long-jobs-step-1-listening-only
- Hunter S. Thompson, *Fear and Loathing in Las Vegas* (1971), Part One, Chapter 1; also adapted in the 1998 film.
- PDF of *The UNIX-HATERS Handbook*: see source link above.

No new experimental runs are authorized by this file alone.
