"""Run the frozen errands in round order. Start with setsid nohup nice -n 19."""

import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = Path("/media/akuma/scratchpad/collect")
BASE = Path("/media/akuma/scratchpad/errands/root")
RUNS = OUT / "runs"
SETTINGS = HERE.parent / "settings/plain.env"
RUNNER = HERE.parent / "run.sh"
SERVER = "http://192.168.1.183:8080"
FIRST_LIMIT = dt.datetime(2026, 12, 30, 7, 30).timestamp()
START_LIMIT = dt.datetime(2026, 12, 30, 10, 30).timestamp()
TASKS = (
    ("pigeon", "easy"), ("catalog", "medium"), ("population", "hard"),
    ("html4", "easy"), ("iris", "medium"), ("meeting", "hard"),
    ("iceland", "easy"), ("inventory", "medium"), ("dispatch", "hard"),
    ("preferences", "easy"), ("elapsed", "medium"), ("reservations", "hard"),
)
ATTEMPT = re.compile(r"r\d\d-[a-z][a-z0-9]*-a\d+(?:-void)?")
HTTP_ERROR = re.compile(r"^turn failed \(\d+/\d+\): .*"
                        r"(?:HTTPConnectionPool|ConnectionError|Connection refused|"
                        r"RemoteDisconnected|Read timed out|decode (?:error|failed))", re.M | re.I)
stopping = False


class CollectionStop(Exception):
    pass


def stop(_signum, _frame):
    global stopping
    stopping = True


def stamp():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def atomic_write(path, contents):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(contents)
    temporary.replace(path)


def status(message):
    atomic_write(HERE / "STATUS.md", f"""# Errands collection

{stamp()}. {message}

The 12 frozen tasks and their reference solves are documented in [PREFLIGHT.md](PREFLIGHT.md).
Raw runs, health history and the driver PID are in the external collection directory.
[Run ledger](../../../docs/runs/20261230-errands-collect.md)
""")
    print(stamp(), message, flush=True)


class Health:
    def __init__(self):
        self.since = None

    def check(self):
        result = subprocess.run(
            ["curl", "--noproxy", "*", "-fsS", "--max-time", "5", SERVER + "/health"],
            capture_output=True, text=True,
        )
        try:
            up = result.returncode == 0 and json.loads(result.stdout)["status"] == "ok"
        except (ValueError, TypeError, KeyError):
            up = False
        with (OUT / "health.log").open("a") as stream:
            print(stamp(), "ready" if up else "away", result.returncode, file=stream)
        if up:
            self.since = None
        elif self.since is None:
            self.since = time.monotonic()
        return up

    def expired(self):
        return self.since is not None and time.monotonic() - self.since >= 300

    def wait(self, first):
        while not stopping:
            if time.time() >= START_LIMIT:
                raise CollectionStop("Reached the 10:30 local start cutoff.")
            if self.check():
                return
            if first and time.time() >= FIRST_LIMIT:
                raise CollectionStop("No healthy server by 07:30. Zero attempts started.")
            if not first and self.expired():
                raise CollectionStop("Server unavailable for five minutes. Collection stopped.")
            interval = FIRST_LIMIT - time.time() if first else 300 - (time.monotonic() - self.since)
            time.sleep(max(0, min(60, interval)))
        raise CollectionStop("Stop requested.")


def verify():
    for directory, checksums in [(HERE, "SHA256SUMS"),
                                 (HERE.parent.parent, "errands/settings/frozen.sha256")]:
        subprocess.run(["sha256sum", "--quiet", "-c", checksums], cwd=directory, check=True)


def root_for(task):
    fixtures = HERE / (task + ".files")
    if not fixtures.is_dir():
        return BASE
    roots = OUT / "roots"
    roots.mkdir(exist_ok=True)
    root = roots / task
    if not root.exists():
        staging = roots / (task + ".tmp")
        if staging.exists():
            shutil.rmtree(staging)
        subprocess.run(["cp", "-a", str(BASE), str(staging)], check=True)
        (staging / "testbed").mkdir(exist_ok=True)
        subprocess.run(["cp", "-a", str(fixtures) + "/.", str(staging / "testbed")], check=True)
        staging.rename(root)
    return root


def records():
    items = []
    for directory in sorted(RUNS.iterdir()):
        if ATTEMPT.fullmatch(directory.name):
            item = json.loads((directory / "attempt.json").read_text())
            items.append((directory, item))
    return items


def write_ledger():
    ledger = REPO / "docs/runs/20261230-errands-collect.md"
    lines = ["""# Frozen errands collection, 30 December 2026

[Preflight](../../experiments/errands/collect/PREFLIGHT.md) · [Results](../errands-collected.md)

Source revision {}. Bash launches the frozen runner in a disposable Alpine copy.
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
|---|---|---|---:|---|---|""".format(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip())]
    for _, item in records():
        lines.append("| {id} | {level} | {start} | {seconds} | {state} | {reason} |".format(**item))
    atomic_write(ledger, "\n".join(lines) + "\n")


def finish(directory, item, state, reason):
    item.update(state=state, reason=reason,
                seconds=round(time.time() - dt.datetime.fromisoformat(item["start"]).timestamp()))
    atomic_write(directory / "attempt.json", json.dumps(item) + "\n")
    if state == "void" and not directory.name.endswith("-void"):
        directory.rename(directory.with_name(item["id"] + "-void"))
    write_ledger()


def result(directory, run, returncode, outage):
    transcript = directory / (run + ".txt")
    logfile = directory / (run + ".jsonl")
    output = transcript.read_text(errors="replace") if transcript.is_file() else ""
    if outage:
        return "void", "Model health unavailable for five minutes"
    try:
        with logfile.open() as stream:
            rows = [json.loads(line) for line in stream]
    except (OSError, ValueError):
        rows = []
    last_status = rows[-1].get("status", 0) if rows else 0
    failed_turns = "too many failed turns, ending the session" in output
    if last_status >= 500 or (HTTP_ERROR.search(output) and (failed_turns or not rows)):
        return "void", "Model request failed at the server or transport"
    if returncode or not rows:
        return "void", "Frozen runner failed or produced no usable log"
    exits = re.findall(r"^ended with status (\d+)\nseconds \d+\s*\Z", output, re.M)
    if exits and exits[0] not in {"124", "137"}:
        return "void", "Sandbox ended unexpectedly"
    return "finished", "Time limit reached" if exits else "Agent returned"


def run_one(round_number, task, level, attempt, root, health, lock):
    run = f"r{round_number:02}-{task}-a{attempt:02}"
    directory = RUNS / run
    # The ready check and fixture staging can cross the cutoff.
    if stopping or time.time() >= START_LIMIT:
        raise CollectionStop("Stopped before starting the next attempt.")
    directory.mkdir()
    item = dict(id=run, task=task, level=level, round=round_number, start=stamp(),
                seconds="", state="running", reason="")
    atomic_write(directory / "attempt.json", json.dumps(item) + "\n")
    command = ["bash", str(RUNNER), str(root), str(HERE / (task + ".txt")), str(directory), run]
    env = dict(os.environ, SETTINGS=str(SETTINGS), GYM_SERVER=SERVER)
    atomic_write(directory / "command.json", json.dumps({"SETTINGS": str(SETTINGS), "argv": command}) + "\n")
    write_ledger()
    status(f"Running {run}. The remaining tasks will continue in round order.")
    outage = False
    with (directory / "runner.log").open("w") as output:
        process = subprocess.Popen(
            command, env=env, cwd=REPO, stdout=output, stderr=subprocess.STDOUT,
            pass_fds=(lock,),
        )
        while True:
            try:
                code = process.wait(timeout=60)
                break
            except subprocess.TimeoutExpired:
                if not outage and not health.check() and health.expired():
                    outage = True
                    # Let the frozen runner close and copy its logs at its own time limit.
    state, reason = result(directory, run, code, outage)
    finish(directory, item, state, reason)
    if outage:
        raise CollectionStop("Server unavailable for five minutes. The interrupted attempt is void.")
    if state == "void" and reason != "Model request failed at the server or transport":
        raise CollectionStop(reason + ". Collection stopped.")
    return state


def main():
    with (OUT / "driver.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        atomic_write(OUT / "pid", f"{os.getpid()}\n")
        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        RUNS.mkdir(exist_ok=True)
        health = Health()
        try:
            verify()
            history = records()
            for directory, item in history:
                if item["state"] == "running":
                    finish(directory, item, "void", "Previous driver was interrupted")
            first = not history
            write_ledger()
            if first and time.time() >= FIRST_LIMIT:
                raise CollectionStop("No attempt started by 07:30. Collection stopped.")
            status("Waiting for the first healthy server through 07:30." if first else "Resuming collection.")
            for round_number in range(1, 6):
                for task, level in TASKS:
                    previous = [item for _, item in records()
                                if item["task"] == task and item["round"] == round_number]
                    if any(item["state"] == "finished" for item in previous):
                        continue
                    attempt = len(previous) + 1
                    server_failures = 0
                    while True:
                        if shutil.disk_usage(OUT).free < 10 * 1024**3 + 256 * 1024**2:
                            raise CollectionStop("Disk headroom reached the 10 GiB reserve.")
                        root = root_for(task)
                        health.wait(first)
                        state = run_one(round_number, task, level, attempt, root, health, lock.fileno())
                        first = False
                        if state == "finished":
                            break
                        status(f"Round {round_number}, {task}: void attempt preserved. Waiting for server before retry.")
                        attempt += 1
                        server_failures += 1
                        if server_failures >= 2 and health.check():
                            raise CollectionStop("Two consecutive model request failures with healthy endpoint. Collection stopped.")
            status("Five complete rounds collected. Grading, telemetry and publication follow.")
        except CollectionStop as error:
            status(str(error))
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            status(f"Driver stopped on {type(error).__name__}. See the external driver log.")
            raise


if __name__ == "__main__":
    main()
