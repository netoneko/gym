# LOCA with a short list of tools

Written while the pilot of [plan-loca.md](plan-loca.md) was running and before any of its results had been seen. The same twelve runs: families, state, seed, loads, contexts, order, limits, judge. One thing is different.

## The change

The prompt has one full definition, `describe_tool`. Every other tool is a line: its name and the first sentence of its description. `describe_tool` takes one or more names and returns upstream's definitions word for word. One rule makes the list for every family; no tool is left out, and nothing says which ones a task needs.

- A lookup is a turn and takes time, like any other call.
- A tool may be called without a lookup. The call goes through as it is. We count those calls and how many of them fail.
- The request and our three sentences on calls and minutes are the same as before.

## What it does to the first prompt (8K load, tokens)

| Family | Full | List |
|---|---:|---:|
| ABTesting | 6,361 | 1,430 |
| AcademicWarning | 6,272 | 1,341 |
| ApplyPhDEmail | 8,711 | 1,312 |
| CanvasArrangeExam | 19,217 | 2,525 |
| CanvasListTest | 11,774 | 1,768 |
| ExcelMarketResearch | 7,410 | 1,273 |
| FilterLowSelling | 13,655 | 1,799 |
| MachineOperating | 10,605 | 1,764 |
| NhlB2bAnalysis | 5,481 | 1,268 |
| PayableInvoice | 8,354 | 1,380 |
| SetConfCrDdl | 6,484 | 1,063 |
| UpdateMaterialInventory | 13,096 | 1,728 |
| WoocommerceNewWelcome | 17,150 | 2,286 |
| WoocommerceStockAlert | 15,885 | 2,045 |

All of these can now start at 16K. CourseAssistant is missing: its terminal tool still gets the wrong folder in our setup.

## What we look at

Right answers; what ends the runs; the highest context; lookups; calls without a lookup and how many fail; the same call repeated. Full and list are compared within a context, and 16K with 24K within each kind of list. With three families and one seed this is a look at how he behaves and not proof of an effect.

Seen beforehand in the two smoke runs, which are not results: he used up all 50 turns on guessed table names. A short list does not help with that.

Result: [loca-list.md](loca-list.md).
