# Goose NetBSD tool comparison

This benchmark uses the classic NetBSD download-link prompt and a disposable Akuma box. The three arms use the same Goose version, provider, prompt, and limits. Each arm starts with a fresh box and task tracker. The model should return the amd64 install image URL for the current machine.

| Arm | Tools |
|---|---|
| `bash` | Bash |
| `webfetch` | Bash and HTTP(S) fetch |
| `tasks` | Bash, HTTP(S) fetch, and session-local task list and update |

Build the image without starting a model request:

```bash
bash experiments/goose-netbsd/prepare.sh
```

For a future benchmark, start an OpenAI-compatible server on loopback with the desired model, reset its slots and any cross-request lookup state before each arm, and set the actual model path and revision for logging. The default endpoint is `http://127.0.0.1:8080` and the default model alias is `lfm3`.

```bash
for arm in bash webfetch tasks; do
    GYM_BIN=/bin/bash GYM_RUN_SUMMARY=../../experiments/goose-netbsd/README.md \
        bash experiments/record.sh "netbsd-goose-$arm" experiments/goose-netbsd/run.sh "$arm"
done
```

Keep the model build and settings fixed across the three arms. The 600-second wall-clock deadline bounds each invocation. Goose 1.52 requires numeric turn and repetition limits, so the runner sets both to the maximum unsigned 32-bit value. Report elapsed time to a correct final answer. If the agent never gives one, report the attempt as incomplete and its elapsed time separately. Keep the raw tool trace for diagnosis.

For a new Meow run, pass `MEOW_MAX_REQUESTS=0` to the agent container, or set `TBENCH_MAX_REQUESTS=0` when using the Gym harness. Preserve the wall-clock deadline. The [historical rerun](../../docs/netbsd-rerun.md) used 40 requests. Goose runs have yet to be launched.

## Gym fixture matrix

From the repository root, materialize the reviewed fixtures with `bash experiments/fixtures.sh`. Use `matrix.py OUT --models MODEL.gguf [MODEL.gguf ...]` through `experiments/record.sh` to run the 50-task suite. The matrix owns the local HIP server on port 8080, so leave that port free. The output directory contains a separate attempt, Goose stream, and verifier log per model, arm, and task. Reusing the output directory resumes unfinished attempts. See the [matrix protocol](../../docs/goose-task-matrix.md).
