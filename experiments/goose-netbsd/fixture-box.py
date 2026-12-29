"""Stage a reviewed fixture or grade its snapshot inside a separate disposable box."""
import base64
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time

payload = json.load(sys.stdin)
work = Path("/testbed")
work.mkdir(exist_ok=True)
os.chdir(work)

if sys.argv[1] == "grade":
    data = base64.b64decode(payload["snapshot"], validate=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(filter="data")
    Path("/logs/agent").mkdir(parents=True, exist_ok=True)
    Path("/logs/verifier").mkdir(parents=True, exist_ok=True)
    Path("/logs/agent/stdout").write_text(payload["last_bash"] + "\n")
    subprocess.run(["/bin/bash", "-c", payload["grader"]], check=True, timeout=15)
    print("GYM_REWARD", Path("/logs/verifier/reward.txt").read_text().strip(), flush=True)
    sys.exit()

subprocess.run(["/bin/bash", "-c", payload["setup"]], check=True, timeout=15)
Path("/opt/benchmark/instruction.md").write_text(payload["prompt"])
Path("/opt/benchmark/system.txt").write_text(payload["system"])
bash_log = Path("/tmp/gym-bash.jsonl")
os.environ["GYM_BASH_LOG"] = str(bash_log)
start = time.monotonic()
with open("/tmp/gym-goose-output", "wb") as output:
    try:
        result = subprocess.run(
            ["timeout", "-k", "3", str(payload["seconds"]), "/bin/bash",
             "/opt/benchmark/entry.sh", sys.argv[1]],
            stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, check=False,
        )
        status = result.returncode
    finally:
        elapsed = time.monotonic() - start
trace = Path("/tmp/gym-goose-output").read_text(errors="replace")
commands = [json.loads(line) for line in bash_log.read_text().splitlines()] if bash_log.exists() else []
snapshot = io.BytesIO()
budget = 2_000_000

def snapshot_entry(item):
    global budget
    if item.isfile():
        budget -= item.size
        if budget < 0:
            raise ValueError("Fixture snapshot exceeds two megabytes")
    return item if item.isfile() or item.isdir() or item.issym() else None

# A tree the model grew past the budget (`cat *.txt > all.txt` reading its own output) is the model's failure, not the box's.
oversized = False
try:
    with tarfile.open(fileobj=snapshot, mode="w:gz") as archive:
        archive.add(".", filter=snapshot_entry)
except ValueError:
    oversized, snapshot = True, io.BytesIO()
print("GYM_CASE", json.dumps({
    "elapsed_s": round(elapsed, 3), "exit": status, "trace": trace,
    "last_bash": commands[-1] if commands else "SKIP", "bash_calls": len(commands),
    "oversized": oversized, "snapshot": base64.b64encode(snapshot.getvalue()).decode(),
}), flush=True)
