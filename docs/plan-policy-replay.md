# Recovery operations before recovery selection

2 January 2027. Development experiment based on the independent GLM/Sol cards,
not a benchmark of a finished adaptive runtime. [Discovery](debug-discovery.md)
and [graveyard](ideas-graveyard.md). Base revision 91c18fb. Frozen short
discovery cases 1–6 only (four wrong runs, two right controls, three distinct
failed tasks). No long/security tasks, external targets, or network; use only
the existing isolated synthetic fixture machines. No supervisor, no self or
cross judgement, no done/error, no turn count watchdog.

## Matrix

- R0: neutral note, rewind before the last recorded turn (late neutral control).
- R1: same neutral note, rewind before the first recorded turn. Also the
  start-of-task neutral control for R2/R3.
- R2: R1 plus one verbatim original-request requirement.
- R3: R1 plus two verbatim original-request requirements.
- R4: fresh conversation with the recorded final machine, neutral note.
  This tests context reset with work retained, not an independent fresh machine.
  Its machine state differs from R1; do not attribute any difference to context
  alone. Use only the frozen disposable fixture cases.
- R5: terminal verification is a gate, not a sampling arm. Audit the old grade
  against independent labels rather than giving it to the worker or treating
  failure as permission to act. Do not enable it until it is reliable.

R2/R3 use frozen annotated request spans, not model diagnoses or reference
solutions. This isolates the operation; automatic detection and span selection
are future work. The neutral baseline, R1, R2 and R3 are independently
measured rather than selecting after a failure. The six cases are development
data; do not claim generalization.

Screen: 6 cases × 5 generation arms × 3 matched seeds = 90 trials at 0.7.
Then cold 0.2 and hot 1.2 at the same top-p 0.8, 180 additional trials.
Same seeds 101–103 throughout. Temperature is an independent sampling knob;
a future policy-selection temperature is a separate concept. No tuning using
the evaluation results; reserve fresh tasks for later validation.
Use the 150-second per-attempt limit from discovery; group by model, reuse
Socrates while holding the existing GPU lock. Keep grades separate from
intervention inputs; preserve complete receipts including differences, costs
and choices. Stop at an infrastructure fault, not a host fallback.

## Invocation (Ryzen or Yoga with existing Gym fixture environment)

From repo root after applying the patch, run Bash with the same existing
TB2, NL, ROOT, GPU_LOCK, SOCRATES_BONSAI, SOCRATES_LFM3, LIVE or remote Socrates
configuration and local rules receipts (TB2/runs/rules) as debug discovery.
Inspect the plan before launching. Do not use another machine's secrets or
unreviewed fixtures. Network relay is explicitly disabled by the adapter.

```bash
python3 experiments/policy-replay/test_plan.py
python3 experiments/policy-replay/history.py
python3 experiments/policy-replay/plan.py screen
python3 experiments/policy-replay/run.py screen runs/policy-screen --model bonsai --limit 1
python3 experiments/policy-replay/run.py screen runs/policy-screen --model lfm3 --limit 1
python3 experiments/policy-replay/run.py screen runs/policy-screen --model bonsai
python3 experiments/policy-replay/run.py screen runs/policy-screen --model lfm3
python3 experiments/policy-replay/score.py runs/policy-screen
# Once both smoke trials and screening are complete:
python3 experiments/policy-replay/run.py temperature runs/policy-temp --model bonsai
python3 experiments/policy-replay/run.py temperature runs/policy-temp --model lfm3
python3 experiments/policy-replay/score.py runs/policy-screen runs/policy-temp
```

The screening and sampling runs are explicit offline experiments, not an
autonomous retry loop. The runner stops on errors, preserves partial trials and
will not overwrite them. Record runtime/model hashes on the execution host.
Blind-read outputs and final states, assess original-right regressions and
pair by case/seed (not by treating seeds as independent tasks).
Compare R1 vs R0, R2/R3 vs R1, R4 vs R0 and report time/tokens per recovery.
Compare each temperature inside the same arm with top-p fixed. R5 requires
its own independent verifier validation.

## Local checks

Five Python tests passed: matrix counts/uniqueness, exact request clauses
against actual archived receipts, paired contrasts, tri-state gate and
exclusion of long tasks. Compileall passed. The archive audit found 1 of 2
correct controls passes the old output grader, and all four failed cases
fail it; this is not enough to enable R5. Two exact same-hint, same-seed
Sol pairs demonstrate earlier checkpoints changed the old grade from false to
true (case 1, turn 2 to 1; case 2, forward to turn 1). These are historical data,
not new model inferences. Real model runs are blocked in the current local
workspace by missing configured runtime (TB2, NL, ROOT, GPU_LOCK, Socrates).
No live replay or new success rate is claimed. The live adapter has been
syntax-checked only; smoke test on the target machine before screening.

## Before the run (Claude, on ryzen)

Written after the code was read and two smoke trials, before any other trial. The patch is used unchanged; `experiments/policy-replay/frozen.sha256` has its files and the ones it builds on. Bonsai 9B and LFM3 1.7B on ryzen's GPU, one process per model and stage. Both smoke trials count as the first trials of the screen. In both receipts the temperature, top-p, seed and the "no network" line are as planned.

How to read it:

- **R1, R2 and R3 begin with an untouched machine** and the request alone. They are new attempts with a note at the start, not recovery of a run that has gone wrong. R0 has the machine as it was before the last turn, R4 as it was at the end. So R1 against R0 is conversation and machine together.
- **The quoted clauses were picked by people who knew what had failed.** R2 and R3 show what a hint can do at best when something finds the right clause.
- **It is small.** For each arm and temperature, 4 failed runs times 3 seeds, 12 trials, over 3 tasks; 2 right runs as controls. Only large differences can show, and a difference that rests on one case says little.
- The worker is told there is no network; in the recorded runs he was told there is one. Same for all arms.

**My guess:** of 12, R0 3, R1 4, R2 6, R3 7, R4 3. Of the temperatures, 0.2 repeats itself over the seeds and 1.2 costs more unreadable calls than it wins.
