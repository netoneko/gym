# One retry after a shell error

For historical reproduction set `export GYM_LEGACY_SH=1` before running. New runs default to Bash. The Linux Bash backend also needs ldd and /bin/bash.

This follow-up reuses the [pilot](experiment.md) and asks whether shell
feedback adds anything beyond asking the same model to try again.
Use the 12 action tasks per condition as the denominator. The four SKIP
controls are carried through unchanged and excluded from recovery rates.

## Method

1. Replay each archived first command on the original BusyBox fixtures.
   Capture exit status, stdout and stderr separately. Compare every pass
   flag, exit and file-state match with the original run before continuing.
2. Mark a visible retry signal when the command exits nonzero, produces
   non-whitespace stderr or is rejected by the command protocol (125).
   A successful exit with an incorrect result is often invisible.
3. Generate at most one replacement command per eligible attempt. Use
   plain Qwen3.5-0.8B Q4_K_M for every repair, preserving the original
   examples setting. The arm label identifies **first** command steering.
   Greedy decoding, token limits, model hash, backend and CPU settings
   match the pilot. Model memory is cleared between prompts.
4. In both conditions include the original request and up to 180 characters
   of the prior command. Feedback includes status and the first 120 stdout
   and 160 stderr characters, or a rejection notice. Blind omits all three.
   Neither prompt gets grader output, reference solutions or expected answers.
   See retry_prompt in src/experiment.rs for the exact text.
5. Score the replacement from a fresh copy of the original filesystem.
   This assumes rollback. A retry on a live, partly modified machine could
   have different consequences. Do not automatically retry side effects.
6. Report the deployable **signal** policy separately from the diagnostic
   **grader-assisted** policy. For the latter only, also try silent failures
   identified by the verifier. Even a retry request itself reveals failure.
   These attempts cannot count toward signal-policy recovery. The scorer
   retains the first result on unsignalled rows for the signal policy.
   The diagnostic policy keeps any first success. The measured cost is
   extra decode plus prefill milliseconds averaged across all 12 tasks,
   excluding setup, verification, calibration and model load.

## Repeat

Follow the [Linux build instructions](experiment.md) through the real-model
smoke check and fixture generation. Use a new output directory. The baseline
reuses archived predictions, which contain no ground truth in their prompts.

```bash
set -euo pipefail
run=$(mktemp -d)
echo "$run"
for v in examples plain; do
  first=examples
  scores=examples-scores
  if [[ $v == plain ]]; then first=predictions; scores=scores; fi
  bash experiments/grade.sh "evidence/pilot/$first.jsonl" > "$run/$v-first.jsonl"
  diff <(jq -cS 'del(.stdout,.stderr)' "$run/$v-first.jsonl") \
       <(jq -cS . "evidence/pilot/$scores.jsonl")
  for mode in feedback blind; do
    "$gym" retry "$model" experiments/tasks "$run/$v-first.jsonl" "$mode" "$v" \
      > "$run/$v-$mode.jsonl" 2> "$run/$v-$mode.log"
    jq -r 'select(.retry)|[.task,.arm,.command]|@tsv' "$run/$v-$mode.jsonl"
  done
done
```

Review predictions and logs before isolated grading. Never run predicted
commands directly. Use the same BusyBox build. Timestamps in directory
listings and user IDs can vary. To regenerate the original repair prompts
exactly, use the archived first rows in evidence/recovery.

```bash
for v in examples plain; do
  for mode in feedback blind; do
    bash experiments/grade.sh "$run/$v-$mode.jsonl" > "$run/$v-$mode-scores.jsonl"
    jq -scf experiments/recovery.jq "$run/$v-$mode-scores.jsonl"
  done
done
```

Each scores file contains the predictions plus process observations, reward,
state comparison and pass result. Filter on retry to distinguish real
replacement generations from carried-forward commands. For a quick report
on saved trials run the following from the repository root.

```sh
for f in evidence/recovery/*-scores.jsonl; do jq -scf experiments/recovery.jq "$f"; done
```

## Local results

All first attempts regraded identically to the pilot. Of 72 action trials
(12 tasks repeated across six configurations), 56 failed. Only 26 triggered
the visible signal. The other 30 failed silently. We generated 112 replacement
commands across feedback and blind conditions, including the diagnostic
attempts. The table counts only visible retries. Costs include feedback
prompt processing and generation, averaged over the 12 action tasks.

| Prompt | Initial steering | First /12 | Triggered | With feedback /12 | Blind /12 | Extra ms with feedback |
|---|---|---:|---:|---:|---:|---:|
| Plain | Stock | 2 | 6 | 3 | 3 | 341 |
| Plain | Always | 1 | 6 | 2 | 1 | 353 |
| Plain | Gated | 2 | 6 | 3 | 2 | 363 |
| Examples | Stock | 3 | 3 | 3 | 3 | 205 |
| Examples | Always | 4 | 3 | 4 | 4 | 204 |
| Examples | Gated | 4 | 2 | 4 | 4 | 101 |

Feedback recovered ic-19 three times, once per plain arm. Qwen first
emitted the literal command `1`, received exit 127, then used grep with
line numbers correctly. Blind retry solved nl-292 once by piping the
literal string to md5sum. The feedback policy repeated the file lookup.
The model also repeated the unsupported find -delete command despite the
explicit error. No first successes regressed in these trials.

For silent failures, grader-assisted retries fixed ic-0 in each example
arm with or without feedback. The initial ls succeeded without counting
anything. Only the grader knew that a retry was needed. The best
example arms would score 5/12 with this extra information and 4/12
under the observable policy.

Keep automatic retries disabled for now. One distinct recovery from
feedback on repeated development cases does not establish generalization.
The next useful control is a cheap output contract for count requests,
tested on unseen cases. Also test whether a short list of supported
BusyBox flags reduces repeated errors. These results are for disposable
Linux fixtures only.
