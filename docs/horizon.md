# Persist, pivot or stop: a toy worker with a deadline

Phase 0 of Kirill's HTO and tensor programming brief (28 December 2026): a plain simulation, no model and no measured data. A task needs K units of progress
in H minutes. The current route is good (0.60 a minute) or bad (0.12), good with chance 0.45, and the worker only sees whether each minute brought progress.
Tension is the worker's belief that the route is bad. A pivot costs a minute, keeps the progress and draws a new route. The adaptive worker compares its chance
of finishing on this route with that on a new one, pivots for a gain above 0.02 and stops if both are below 0.02. The persistent one never does either.

`experiments/horizon/horizon.cpp`: `test`, `table` (all numbers below; seed 137, 20 000 runs a row) and `sweep`.

| K=10, H | persistent | adaptive | best possible | adaptive minutes | adaptive pivots |
|--:|--:|--:|--:|--:|--:|
| 5 | 0 % | 0 % | 0 % | 0.0 | 0.00 |
| 15 | 18.0 % | 17.9 % | 18.8 % | 7.4 | 0.00 |
| 30 | 45.6 % | 85.3 % | 85.8 % | 20.4 | 2.60 |
| 60 | 55.0 % | 99.7 % | 99.7 % | 22.5 | 3.08 |
| 120 | 95.6 % | 100.0 % | 100.0 % | 24.7 | 1.65 |

The brief's table came out the same to the last digit, and so did its K=24 figures.

- **The simple rule is nearly the best one.** "Best possible" is computed exactly, over every state of time, progress and evidence. The rule is within 1.3 points of it
  everywhere. In this world there is nothing for a cleverer controller to win.
- **"More time makes it tolerate more tension" is made by the 0.02 margin.** Mean tension is 38 % at H=120 and 26 % at H=60, as the brief says. With no margin it is 25 % and
  26 %; with a margin of 0.10 it is 80 % at H=120. With much time left both routes are almost sure to finish, so no pivot can gain 0.02 and the worker stays on a bad route. It
  takes longer and finishes as often: 24.7 minutes at H=120 against 22.5 at H=60. A worker that values its time would not do that. The effect comes from scoring success only.
- **Pivoting pays when there is a bad route to leave and time to use another.** At H=30 it adds 40 points, 13 if a pivot costs six minutes, 16 if the bad route is half as good as the
  good one (0.30). At H=15 it adds nothing in any setting tried.
- **Losing progress matters less than expected**: 37 points instead of 40 at H=30 if a pivot loses all of it, because pivots come early, before there is much to lose.
- **Stopping early gives up partial work.** K=10, H=15: as many successes, 34.4 % of the work done instead of 48.8 %. K=24, H=30: 0 % instead of 0.8 %.

Not done: plots, and route and duration numbers fitted to recorded runs.
