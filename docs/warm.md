# Another temperature after going back: no more right tries (1 January 2027)

Plan, frozen before: [plan-warm.md](plan-warm.md). Seven failed runs, two places each, seeds 1 to 8, 336 new tries on ryzen beside the 112 stock ones of the [rewind study](back.md). Exploratory: runs chosen because they failed. Right means the first write of the file.

| | Temperature, top_p | Right of 112 | Minus stock, mean of the runs | Only this right / only stock right | Never wrote | Different files at a place |
|---|---|---:|---:|---:|---:|---:|
| `stock` | 0.7, 0.8 | 37 | | | 4 | 3.3 |
| `cold` | 0.2, 0.8 | 34 | -3 points [-17, +13] | 9 / 12 | 13 | 2.1 |
| `hot` | 1.2, 0.8 | 33 | -4 [-11, +4] | 9 / 13 | 3 | 3.9 |
| `wide` | 1.2, 0.95 | 39 | +2 [-4, +7] | 16 / 14 | 2 | 4.3 |

- **None of the three is apart from stock.** More than about 7 points for `wide` and 4 for `hot` is unlikely; for `cold` the range is wide.
- **`cold` follows the run:** 15 of 16 against 9 in `chain-7`, 16 against 14 in `chain-5`; 3 against 7 in `chain-3`, 0 against 4 in `chain-2`. It also ended more often without a write.
- **`wide` gives other tries, not more right ones.** 16 were right only with it, 14 only without.
- **`chain-9` and `chain-11` stay as they are:** 0 of 96 in the new arms, 1 of 32 with stock. There the wrong command is what Bonsai means, not bad luck.
- **The guesses:** `hot` within 5 points: yes. `wide` within 10 in all: yes; that it repairs places where stock never does: once, `chain-8` from the start, 2 of 8. `cold` better at good places and worse at bad: so it looks.

What is active there: at the place itself the same for every arm, as the temperature comes after the layers. What follows is recorded under [plan-trace.md](plan-trace.md).

Table `evidence/warm/ryzen.txt`, tries `evidence/warm/tries.jsonl.xz`.
