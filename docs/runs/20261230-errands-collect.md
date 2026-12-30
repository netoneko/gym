# Frozen errands collection, 30 December 2026

[Preflight](../../experiments/errands/collect/PREFLIGHT.md) · [Results](../errands-collected.md)

Source revision df33ad0d09b0873b6a069796d627f7f5135e9779. Bash launches the frozen runner in a disposable Alpine copy.
Each invocation uses `SETTINGS=<absolute path>/experiments/errands/settings/plain.env bash experiments/errands/run.sh ROOT REQUEST.txt OUT N`.
The 12 preflighted requests each get one fresh box per round. No comparison arm was run.
Ternary-Bonsai-2-9B Q2_0, variant q2p, documented SHA256
`1f884aa56aacd2bbbb2e4b7abaead2b1102b74a9c75a23fc33dab916813a384d`.
The serving file hash and llama.cpp revision were unavailable for direct verification.
Frozen context 12,288, one slot, flash attention on, temperature 0.7, top-p 0.8, top-k 20, min-p 0.
The prompt and runtime limits are in [the frozen manifest](../../experiments/errands/settings/frozen.sha256).
The driver runs at niceness 19, with no local inference or GPU.
Wall seconds are per attempt. Energy and monetary cost were not measured.
The raw command, sandbox outputs and health diagnostics are stored outside Git.

| Attempt | Level | Start local | Wall seconds | State | Reason |
|---|---|---|---:|---|---|
| r01-catalog-a01 | medium | 2026-12-30T06:34:07+02:00 | 601 | finished | Time limit reached |
| r01-dispatch-a01 | hard | 2026-12-30T07:24:33+02:00 | 267 | finished | Agent returned |
| r01-elapsed-a01 | medium | 2026-12-30T07:29:14+02:00 | 43 | finished | Agent returned |
| r01-html4-a01 | easy | 2026-12-30T06:54:08+02:00 | 370 | finished | Agent returned |
| r01-iceland-a01 | easy | 2026-12-30T07:10:44+02:00 | 601 | finished | Time limit reached |
| r01-inventory-a01 | medium | 2026-12-30T07:20:45+02:00 | 229 | finished | Agent returned |
| r01-iris-a01 | medium | 2026-12-30T07:00:17+02:00 | 27 | finished | Agent returned |
| r01-meeting-a01 | hard | 2026-12-30T07:00:44+02:00 | 601 | finished | Time limit reached |
| r01-pigeon-a01 | easy | 2026-12-30T06:30:06+02:00 | 242 | finished | Agent returned |
| r01-population-a01 | hard | 2026-12-30T06:44:07+02:00 | 601 | finished | Time limit reached |
| r01-preferences-a01 | easy | 2026-12-30T07:28:59+02:00 | 15 | finished | Agent returned |
| r01-reservations-a01 | hard | 2026-12-30T07:29:57+02:00 | 251 | finished | Agent returned |
| r02-catalog-a01 | medium | 2026-12-30T07:41:27+02:00 | 305 | finished | Agent returned |
| r02-dispatch-a01 | hard | 2026-12-30T08:15:53+02:00 | 234 | finished | Agent returned |
| r02-elapsed-a01 | medium | 2026-12-30T08:20:01+02:00 | 46 | finished | Agent returned |
| r02-html4-a01 | easy | 2026-12-30T07:56:31+02:00 | 268 | finished | Agent returned |
| r02-iceland-a01 | easy | 2026-12-30T08:12:03+02:00 | 179 | finished | Agent returned |
| r02-inventory-a01 | medium | 2026-12-30T08:15:01+02:00 | 53 | finished | Agent returned |
| r02-iris-a01 | medium | 2026-12-30T08:00:58+02:00 | 65 | finished | Agent returned |
| r02-meeting-a01 | hard | 2026-12-30T08:02:03+02:00 | 600 | finished | Time limit reached |
| r02-pigeon-a01 | easy | 2026-12-30T07:34:08+02:00 | 440 | finished | Agent returned |
| r02-population-a01 | hard | 2026-12-30T07:46:31+02:00 | 601 | finished | Time limit reached |
| r02-preferences-a01 | easy | 2026-12-30T08:19:47+02:00 | 14 | finished | Agent returned |
| r02-reservations-a01 | hard | 2026-12-30T08:20:46+02:00 | 443 | finished | Agent returned |
| r03-catalog-a01 | medium | 2026-12-30T08:34:33+02:00 | 255 | finished | Agent returned |
| r03-dispatch-a01 | hard | 2026-12-30T09:11:46+02:00 | 53 | finished | Agent returned |
| r03-elapsed-a01 | medium | 2026-12-30T09:12:52+02:00 | 41 | finished | Agent returned |
| r03-html4-a01 | easy | 2026-12-30T08:48:08+02:00 | 474 | finished | Agent returned |
| r03-iceland-a01 | easy | 2026-12-30T09:04:17+02:00 | 394 | finished | Agent returned |
| r03-inventory-a01 | medium | 2026-12-30T09:10:51+02:00 | 56 | finished | Agent returned |
| r03-iris-a01 | medium | 2026-12-30T08:56:02+02:00 | 100 | finished | Agent returned |
| r03-meeting-a01 | hard | 2026-12-30T08:57:41+02:00 | 396 | finished | Agent returned |
| r03-pigeon-a01 | easy | 2026-12-30T08:28:09+02:00 | 384 | finished | Agent returned |
| r03-population-a01 | hard | 2026-12-30T08:38:48+02:00 | 560 | finished | Agent returned |
| r03-preferences-a01 | easy | 2026-12-30T09:12:38+02:00 | 15 | finished | Agent returned |
| r03-reservations-a01 | hard | 2026-12-30T09:13:32+02:00 | 250 | finished | Agent returned |
| r04-catalog-a01 | medium | 2026-12-30T09:24:24+02:00 | 419 | finished | Agent returned |
| r04-dispatch-a01 | hard | 2026-12-30T09:59:51+02:00 | 124 | finished | Agent returned |
| r04-elapsed-a01 | medium | 2026-12-30T10:02:08+02:00 | 327 | finished | Agent returned |
| r04-html4-a01 | easy | 2026-12-30T09:35:27+02:00 | 511 | finished | Agent returned |
| r04-iceland-a01 | easy | 2026-12-30T09:54:56+02:00 | 72 | finished | Agent returned |
| r04-inventory-a01 | medium | 2026-12-30T09:56:08+02:00 | 223 | finished | Agent returned |
| r04-iris-a01 | medium | 2026-12-30T09:43:57+02:00 | 369 | finished | Agent returned |
| r04-meeting-a01 | hard | 2026-12-30T09:50:05+02:00 | 291 | finished | Agent returned |
| r04-pigeon-a01 | easy | 2026-12-30T09:17:41+02:00 | 403 | finished | Agent returned |
| r04-population-a01 | hard | 2026-12-30T09:31:22+02:00 | 246 | finished | Agent returned |
| r04-preferences-a01 | easy | 2026-12-30T10:01:55+02:00 | 13 | finished | Agent returned |
| r04-reservations-a01 | hard | 2026-12-30T10:07:35+02:00 | 37 | finished | Agent returned |
| r05-catalog-a01 | medium | 2026-12-30T10:11:10+02:00 | 178 | finished | Agent returned |
| r05-html4-a01 | easy | 2026-12-30T10:24:08+02:00 | 96 | finished | Agent returned |
| r05-iris-a01 | medium | 2026-12-30T10:25:43+02:00 | 97 | finished | Agent returned |
| r05-meeting-a01 | hard | 2026-12-30T10:27:20+02:00 | 600 | finished | Time limit reached |
| r05-pigeon-a01 | easy | 2026-12-30T10:08:11+02:00 | 179 | finished | Agent returned |
| r05-population-a01 | hard | 2026-12-30T10:14:08+02:00 | 600 | finished | Time limit reached |

Collection ended at 10:37 local time after the last attempt started before the 10:30 cutoff.
The ledger lists 54 finished attempts across four full rounds and half of round five.
The linked report gives outcomes, observed failures, the older comparison and interpretation limits.
