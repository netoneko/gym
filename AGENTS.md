# Working on Gym

- Read docs/experiment.md and docs/results.md before changing the pilot.
  Keep the deployment CLI Rust and musl-friendly. Put llama-specific work
  behind the probe feature. Keep agent.py as a reference.
- Build against matching stock llama.cpp headers and libraries. Keep FFI
  lifetimes explicit. Reset model memory between independent trials.
  Check stderr for decode errors and discard incomplete runs.
- Run cargo fmt --check, cargo test --locked and cargo clippy --locked
  --all-targets -- -D warnings. For probe changes repeat with --features probe
  and run the real-model smoke check in docs/experiment.md when available.
- Predictions are untrusted input. Never eval them in the host shell.
  Run only reviewed fixtures in disposable, isolated environments. Never
  expose graders, secrets or the repo to the agent. A missing sandbox is
  an infrastructure failure. Do not substitute host execution.
- Keep source revisions, dataset licenses and task IDs with the experiment.
  Read Akuma from committed blobs only and exclude submodules. Keep
  calibration, probe fitting and evaluation distinct. Treat the published
  pilot as development data. Use fresh cases for claims of generalization.
- Preserve raw runs and record model hash, llama revision, runtime settings,
  prompt, controls and grading changes. Never commit GGUFs or build artifacts.
  Report abstentions separately from actual task completions.
- Record every benchmark invocation in docs/. Use bash experiments/record.sh
  with a descriptive label for native runs. Include failures, baseline
  differences, command, model hash, environment, costs and conclusions in
  the linked run summary. Transfer remote notes and evidence back to Git.
  Use Bash for new test runs. Keep legacy sh reproduction explicitly labeled.
- Log your oofs in agents/oofs.md: mistakes of yours and surprises that cost
  time. Newest first, under the date: what happened, how it came out, what
  you do now. Write it the same day, and commit it with the work it belongs
  to. Include the ones the user found and any wrong claim you had to take
  back. The file was started by Claude; other agents sign their entries.
