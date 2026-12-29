# Tool combinations and Ternary-Bonsai, 29 December 2026

`rows/SUITE-MODEL-ROUND-TOOLS.jsonl`: one line a task, `reward` 1 = passed. `transcripts.tar.xz`: each task's requests and transcript. Results and
conditions: `docs/tool-combinations.md`.

| model in file names | what | machine |
|---|---|---|
| `lfm3`, `ministral`, `gemma` | LFM3-1.7B, Ministral 3 3B, Gemma 4 E2B | workstation, Radeon 780M, Linux |
| `bonsai` | Ternary-Bonsai-2.5-27B Q2_0 | the same |
| `b9yoga` | Ternary-Bonsai-2-9B Q2_0 | yoga, Radeon 840M, Akuma |

`tasks50-bonsai`: eight more tasks were lost to GPU errors when the desktop crashed and are left out, so its 5 tasks say little.
