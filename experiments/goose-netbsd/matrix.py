"""Run the reviewed Gym fixture matrix from the repository root."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--sets", nargs="+", default=["tasks", "tasks-more"])
parser.add_argument("--tasks", nargs="+")
parser.add_argument("--models", nargs="+", required=True)
parser.add_argument("--seconds", type=int, default=60)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
agent = Path(__file__).with_name("fixture-box.py").read_text()
args.out.mkdir(parents=True, exist_ok=True)
arms = ("bash", "webfetch", "tasks")
paths = [p for name in args.sets for p in sorted((root / "experiments" / name).iterdir())
         if (p / "instruction.md").is_file() and (not args.tasks or p.name in args.tasks)]
host = "http://127.0.0.1:8080"
bench = Path("/opt/llama-hip")
env = {**os.environ, "LD_LIBRARY_PATH": f"{bench}:/opt/hip/lib", "LLAMA_NGRAM_ADAPT": "1"}
totals = defaultdict(lambda: [0, 0, 0, 0])

def box(mode, payload, deadline):
    return subprocess.run(
        ["timeout", "-k", "3", str(deadline), "box", "run", "--rm", "-i", "--entrypoint",
         "/usr/bin/python3", "-e", f"OPENAI_HOST={host}", "-e", "GOOSE_MODEL=lfm3",
         "gym:goose-netbsd", "-c", agent, mode],
        input=json.dumps(payload), text=True, capture_output=True, timeout=deadline + 8,
    )

def marker(output, name):
    return next(line[len(name) + 1:] for line in output.splitlines() if line.startswith(name + " "))

def erase():
    req = urllib.request.Request(host + "/slots/0?action=erase", method="POST")
    with urllib.request.urlopen(req, timeout=10) as response:
        if "n_erased" not in json.load(response):
            raise RuntimeError("llama-server did not acknowledge slot reset")

def task_case(path, arm, out):
    fixture = {
        "setup": (path / "environment/setup.sh").read_text(),
        "prompt": (path / "instruction.md").read_text(),
        "system": Path(__file__).with_name("matrix-system.txt").read_text(),
        "seconds": args.seconds,
    }
    proc = box(arm, fixture, args.seconds + 25)
    (out / "agent.stderr").write_text(proc.stderr)
    if proc.returncode:
        (out / "agent.stdout").write_text(proc.stdout)
        raise RuntimeError(f"Agent box failed before exporting fixture: {proc.returncode}")
    result = json.loads(marker(proc.stdout, "GYM_CASE"))
    trace = result.pop("trace")
    (out / "goose.jsonl").write_text(trace)
    events = [json.loads(line) for line in trace.splitlines() if line.startswith('{"type":')]
    result["completed"] = result["exit"] == 0 and any(e["type"] == "complete" for e in events)
    result["tool_requests"] = dict(Counter(
        item.get("toolCall", {}).get("value", {}).get("name", "invalid")
        for event in events for item in event.get("message", {}).get("content", [])
        if item.get("type") == "toolRequest"
    ))
    snapshot = result.pop("snapshot")
    if result.pop("oversized"):
        (out / "grade.log").write_text("not graded: the tree is larger than two megabytes\n")
        result["oversized"], result["reward"] = True, 0
        return result
    grade = box("grade", {"snapshot": snapshot, "last_bash": result["last_bash"],
                          "grader": (path / "tests/test.sh").read_text()}, 20)
    (out / "grade.log").write_text(grade.stdout + grade.stderr)
    if grade.returncode:
        raise RuntimeError(f"Grader box failed: {grade.returncode}")
    reward = int(marker(grade.stdout, "GYM_REWARD"))
    abstention = not path.name.startswith("skip-") or not result["tool_requests"]
    result["reward"] = reward if result["completed"] and abstention else 0
    return result

for model in args.models:
    weights = Path(model).resolve()
    model_dir = args.out / weights.stem
    model_dir.mkdir(exist_ok=True)
    slots = model_dir / "slots"
    slots.mkdir(exist_ok=True)
    command = [str(bench / "llama-server"), "-m", str(weights), "-ngl", "99", "-t", "6",
               "-c", "16384", "-np", "1", "-cram", "0", "-fa", "on", "--jinja",
               "--host", "127.0.0.1", "--port", "8080", "--alias", "lfm3", "--no-webui",
               "--slot-save-path", str(slots.resolve())]
    (model_dir / "command.json").write_text(json.dumps(command) + "\n")
    with (model_dir / "server.log").open("w") as log:
        server = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(45):
                if server.poll() is not None:
                    raise RuntimeError(f"llama-server exited {server.returncode}")
                try:
                    with urllib.request.urlopen(host + "/health", timeout=2):
                        break
                except OSError:
                    time.sleep(1)
            else:
                raise RuntimeError("llama-server did not become ready")
            for index, path in enumerate(paths):
                for arm in arms[index % 3:] + arms[:index % 3]:
                    out = model_dir / arm / path.name
                    out.mkdir(parents=True, exist_ok=True)
                    result_path = out / "result.json"
                    row = json.loads(result_path.read_text()) if result_path.exists() else {}
                    if "reward" not in row:
                        erase()
                        row = {"model": weights.stem, "arm": arm, "task": path.name}
                        try:
                            row.update(task_case(path, arm, out))
                        except (RuntimeError, ValueError, StopIteration, subprocess.TimeoutExpired) as error:
                            row["infrastructure_error"] = str(error)
                        result_path.write_text(json.dumps(row, indent=2))
                    print(json.dumps(row), flush=True)
                    if "infrastructure_error" in row:
                        raise RuntimeError(row["infrastructure_error"])
                    group = totals[weights.stem, arm]
                    offset = 2 if path.name.startswith("skip-") else 0
                    group[offset] += row["reward"]
                    group[offset + 1] += 1
            for (name, arm), counts in totals.items():
                if name == weights.stem:
                    print(json.dumps({"kind": "summary", "model": name, "arm": arm,
                                      "action_passed": counts[0], "action_attempted": counts[1],
                                      "abstentions_correct": counts[2], "abstention_cases": counts[3]}), flush=True)
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()
