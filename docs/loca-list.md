# LOCA with a short list of tools: all twelve runs (1 January 2027)

Plan: [plan-loca-list.md](plan-loca-list.md). Gym-adapted, not official LOCA-bench scores. The comparison is [loca-pilot.md](loca-pilot.md), with every tool's full definition in the prompt. Evidence with every turn: `evidence/loca/list.jsonl` and `pilot.jsonl`. **Three families, one seed: a look at how runs go and not proof of an effect.**

## In short

| | 16K, full | 16K, list | 24K, full | 24K, list |
|---|---:|---:|---:|---:|
| Right | 0 / 6 | 0 / 6 | 0 / 6 | 0 / 6 |
| Came to a claim | 0 / 6 | 3 / 6 | 2 / 6 | 4 / 6 |
| Context full | 5 / 6 | 3 / 6 | 4 / 6 | 2 / 6 |
| Reading the first prompt, all six, seconds | 280 | 49 | 280 | 48 |

- **No run is right, in either kind of list and at either context.**
- **At 8K load the short list is enough.** All six runs came to a claim, and none went above 15,644 tokens, so 24K had nothing to add.
- **At 16K load it is not.** One of six runs came to a claim, as with full definitions, and SetConfCrDdl fared worse.
- **The short list has a price: he cannot see what a tool can do.** See SetConfCrDdl below.

| Load | Task | Context | End | Turns | Seconds | Highest context | Repeated calls | Lookups | Wrong parameters |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| 16K | ABTesting | 16K | context | 40 | 380 | 16,384 | 2 | 1 | 5 |
| 16K | ABTesting | 24K | claimed done, wrong | 36 | 369 | 16,053 | 3 | 1 | 3 |
| 16K | CanvasListTest | 16K | context | 15 | 161 | 16,333 | 0 | 0 | 0 |
| 16K | CanvasListTest | 24K | context | 27 | 415 | 24,576 | 1 | 1 | 4 |
| 16K | SetConfCrDdl | 16K | context | 3 | 63 | 9,263 | 1 | 0 | 0 |
| 16K | SetConfCrDdl | 24K | context | 4 | 115 | 17,045 | 2 | 0 | 0 |
| 8K | ABTesting | 16K | claimed done, wrong | 34 | 344 | 14,328 | 4 | 0 | 2 |
| 8K | ABTesting | 24K | claimed done, wrong | 33 | 218 | 10,573 | 2 | 0 | 2 |
| 8K | CanvasListTest | 16K | claimed done, wrong | 23 | 236 | 14,582 | 2 | 0 | 0 |
| 8K | CanvasListTest | 24K | claimed done, wrong | 23 | 234 | 14,582 | 2 | 0 | 0 |
| 8K | SetConfCrDdl | 16K | claimed done, wrong | 12 | 225 | 14,832 | 0 | 0 | 4 |
| 8K | SetConfCrDdl | 24K | claimed done, wrong | 16 | 221 | 15,644 | 0 | 0 | 4 |

## What the runs show when read

- **SetConfCrDdl, 16K load: the list did harm.** The mail has three pages. With full definitions he asked for page 1, 2 and 3. With the list he says "Let me get the next page of emails" and sends the same call again, because the line does not say that there is a `page`. Two or three times 7,715 tokens of the same mail filled the context. He did not look the tool up. At 8K load he read the first page only, 20 of 23 mails, and went on.
- **SetConfCrDdl, 8K load:** the entries are at the deadline and not three hours before; he did not open the note in the workspace that says so.
- **CanvasListTest, 8K load:** the table of quizzes is right in every field, at both contexts. The table of assignments has one row, a homework that had been handed in already; he did not check that.
- **CanvasListTest, 16K load:** the first 15 calls are the same at both contexts. At 16K the room ends while he reads announcements. At 24K he reads all of them, guesses parameter names four times, looks the tool up, and writes two files with names of his own instead of the two that were given.
- **ABTesting:** the same misreading in the runs that came to a claim at 8K load: rows A and B in place of the scenarios.
- **Lookups:** 3 in 12 runs. 24 calls were refused for wrong parameters; with full definitions none was.

## What follows

1. A list with the names of the parameters, `email_get_emails(folder?, page?, page_size?)`, would show that there are pages. Its size is in the table below. It is not tried yet.
2. One answer of 7,000 tokens and more fills the context at 16K load whatever the prompt looks like. That belongs to the experiment on history and compaction.
3. What is wrong in the finished runs is mostly care: a note that was not opened, a check that was not made, a table that was misread. More room does not change that.

First prompt in tokens, without the request itself:

| Family | Full | Names and a sentence | With parameter names |
|---|---:|---:|---:|
| ABTesting | 6,128 | 1,197 | 1,439 |
| ApplyPhDEmail | 8,630 | 1,255 | 1,511 |
| CanvasArrangeExam | 18,983 | 2,291 | 3,234 |
| CanvasListTest | 11,615 | 1,609 | 2,130 |
| SetConfCrDdl | 6,448 | 1,027 | 1,264 |
| WoocommerceNewWelcome | 17,058 | 2,194 | 2,914 |
| WoocommerceStockAlert | 15,746 | 1,906 | 2,542 |

A `?` marks a parameter that may be left out.
