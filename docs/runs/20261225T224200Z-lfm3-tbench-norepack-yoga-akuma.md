# LFM3 tbench on the yoga7 under Akuma: weight repacking off (2026-12-26 00:42 local)

**Question.** llama-bench showed repacking (`CPU_REPACK`, Q4_K into the AVX-512 layout) costs load time
(0.43 -> 0.73 s) and prefill (495 -> 303 tok/s) but buys decode (40.8 -> 43.6 tok/s). Which wins for an agent?

**Setup.** yoga7 (Ryzen AI 7 445), Akuma `lfm3-yoga` 955b8f97 (powersaved: `cppc_max=160` on the charger, fans
full from 87 C). LFM3 1.7B Q4_K_M (md5 dfa2e5d679b76850444951bf15403fbb). `llama-server -t 8 -tb 12 -c 32768 -np 2
-fa on -ctk q8_0 --jinja --no-repack`. Harness `experiments/tbench/` (run.py, meow.py), condition `system-bg12000`,
`TBENCH_MAX_REQUESTS=20 TBENCH_TOOL_MAX_CHARS=5000`, 16 tasks. Baseline: `cpu-fa945add-Q4_K_M-2312` (repack on,
same condition, 2 passes; `20261225T163700Z-lfm3-tbench-meow-akuma.md`'s series).

**Commands.** `experiments/tbench/cpu-norepack.sh` (pass 1); pass 2 `run.py cpu-norepack-Q4_K_M-pass2-0054 ... system-bg12000 1`.

| | solved | wall | generated | generated per wall-s |
|---|---|---|---|---|
| repack on, pass 1 | 12/16 | 177.5 s | 6946 tok | 39.1 |
| repack on, pass 2 | 12/16 | 199.8 s | 7639 tok | 38.2 |
| repack off, pass 1 | 14/16 | 515.4 s | 18505 tok | 35.9 |
| repack off, pass 2 | 14/16 | 209.2 s | 7763 tok | 37.1 |

**Conclusion.** Repack on is ~6 % faster per generated token, llama-bench's decode gap (7 %): the workload is
decode-bound and repacking's prefill/load cost does not show. Keep repacking on. The score difference (28 vs 24 of
32) is not attributable to repacking with two passes; pass 1 alone generated 2.4x pass 2's tokens on the same tasks.

**Failures.** The first attempt at pass 2 was lost: the host disk filled (a 4 GB image copy for another experiment),
meow's request log was cut mid-line, meow dropped the turn and idled, and run.py then crashed on the cut line. Both
fixed in `experiments/tbench/` (787edf3). Pass 2 was rerun as its own directory.

**Thermal.** `thermal-guard-e2e.log`: hottest core 84.6 C, mean 24.4 W over pass 1; the fan rule never fired.

**Evidence.** `evidence/lfm3/yoga/norepack-tbench-20261226/`.
