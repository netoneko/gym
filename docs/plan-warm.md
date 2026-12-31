# Plan: another temperature after going back

Kirill's idea: change the temperature on a rewind, see whether it helps, and what is active there. Written before any such try, while the [rewind study](plan-back.md) (stock choice) was at 163 of its 400 tries; its first three seeds had been looked at.

**Two settings, not one.** The recorded runs choose with top_p 0.8 and temperature 0.7, and the share is cut off **before** the temperature is used. Where the best token has 80% or more, no temperature changes anything.

| Arm | Temperature | top_p | |
|---|---:|---:|---|
| `stock` | 0.7 | 0.8 | from the rewind study, not run again |
| `cold` | 0.2 | 0.8 | nearly always the best |
| `hot` | 1.2 | 0.8 | the same candidates, more evenly |
| `wide` | 1.2 | 0.95 | more candidates too |

The setting holds from the place to the end of the try, also for later commands.

**Places:** the start of the turn with the bad write and the middle of its thought, in all seven runs: 14. **Seeds** 1 to 8, as there. 336 tries, about an hour on ryzen, seed by seed through all places and arms. The first three stock tries of the study are first made again with the new program; other words stop it.

**Main comparison:** share of right first writes, `wide` minus `stock`, then `hot` and `cold`, same places and seeds, by run, mean of the seven with a 95% interval from drawing runs. Three comparisons: read them together. Also: how many different files the tries of a place wrote, unreadable calls, tries that never wrote.

**Guess, before:** `hot` within 5 points of stock; `wide` finds repairs in places where stock has none, but breaks more elsewhere, so within 10 points in all; `cold` makes good places better and bad ones worse.

**What is active there.** At the place itself, exactly the same with any temperature: it only acts on the choice after the layers have finished. Differences begin with the first other token, and are then also differences of text. These tries are recorded with the others, see [plan-trace.md](plan-trace.md).
