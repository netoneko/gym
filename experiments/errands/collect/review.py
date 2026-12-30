"""Collect checker output and telemetry after the driver has stopped."""

import argparse
from collections import Counter
import fcntl
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import drive

sys.path.insert(0, str(drive.HERE.parent.parent / "telemetry"))
import turns


def successful_turns(records):
    return [record for record in records
            if record["kind"] == "turn" and record["response"].get("choices")]


def measure(records, rows):
    model_turns = successful_turns(records)
    results = {
        msg["tool_call_id"]: msg["content"]
        for record in model_turns
        for msg in record["request"]["messages"]
        if msg["role"] == "tool"
    }
    metrics = Counter()
    seen = set()
    closest = []
    tool_rows = []
    for record, row in zip(model_turns, rows, strict=True):
        message = record["response"]["choices"][0]["message"]
        calls = turns.tools_of(message)
        all_results_seen = bool(calls)
        for call_id, _, _ in calls:
            metrics["calls"] += 1
            if call_id not in results:
                metrics["calls_without_logged_result"] += 1
                all_results_seen = False
                continue
            metrics["calls_with_result"] += 1
            result = results[call_id]
            body, sep, status = result.rpartition("\nExit status: ")
            if not (sep and re.fullmatch(r"-?\d+\s*", status)):
                body, status = result, "unreported"
            status = status.strip()
            lines = {line.strip() for line in body.splitlines() if line.strip()}
            if not lines - seen:
                metrics["no_new_lines"] += 1
                metrics[f"no_new_exit_{status}"] += 1
            if not lines:
                metrics["empty_output"] += 1
                metrics[f"empty_exit_{status}"] += 1
            seen.update(lines)
        if row["likeness"] is not None:
            closest.append(row["likeness"])
        if all_results_seen:
            tool_rows.append(row)
    pairs = [
        (before["new_lines"], after["new_lines"])
        for before, after in zip(tool_rows, tool_rows[1:])
        if after["segment"] == before["segment"] + 1
    ]
    return {"calls": dict(metrics), "closest_prior_similarity": closest,
            "before_after_compaction_new_lines": pairs}


def read_log(logfile):
    if not logfile.is_file():
        return [], [], 0
    records = []
    skipped = 0
    with logfile.open("rb") as stream:
        for line in stream:
            try:
                records.append(json.loads(line))
            except (ValueError, UnicodeError):
                skipped += 1
    if not successful_turns(records):
        return records, [], skipped
    if not skipped:
        return records, turns.rows(logfile), skipped
    # A timeout can interrupt the last write. Keep the original and measure the valid rows.
    with tempfile.TemporaryDirectory(dir=drive.OUT) as staging:
        copy = Path(staging) / logfile.name
        copy.write_text("".join(json.dumps(record) + "\n" for record in records))
        return records, turns.rows(copy), skipped


def review(directory, attempt, output):
    run = attempt["id"]
    box = directory / ("box-" + run)
    logfile = directory / (run + ".jsonl")
    records, rows, skipped = read_log(logfile)
    completed_turns = successful_turns(records)
    for row in rows:
        print(json.dumps(row), file=output)

    item = {key: attempt[key] for key in ("id", "task", "level", "round", "seconds")}
    item["requests"] = sum(rec["kind"] in {"turn", "compact"} for rec in records)
    item["state"] = attempt["state"]
    item["unreadable_log_lines"] = skipped
    item["reason"] = attempt["reason"]
    item["metrics"] = measure(records, rows)
    item["compactions"] = sum(rec["kind"] == "compact" for rec in records)
    item["host_directory"] = str(directory)
    if attempt["state"] == "finished":
        checker = drive.HERE / (attempt["task"] + ".py")
        if checker.is_file():
            checked = subprocess.check_output(
                [sys.executable, "-B", str(checker), str(box / "testbed")], text=True,
            )
            item["artifact"] = json.loads(checked)
        if completed_turns:
            message = completed_turns[-1]["response"]["choices"][0]["message"]
            if not message.get("tool_calls"):
                item["final_answer"] = message.get("content")
    return item


def prepare():
    prepared = []
    destination = drive.OUT / "turns.jsonl"
    scratch = destination.with_suffix(".tmp")
    with scratch.open("w") as output:
        for directory, attempt in drive.records():
            if attempt["state"] == "running":
                raise SystemExit("Resume the driver to close the interrupted attempt before grading.")
            prepared.append(review(directory, attempt, output))
    scratch.replace(destination)
    drive.atomic_write(drive.OUT / "review.json", json.dumps(prepared, indent=2) + "\n")


def finish(grades_path):
    grades = json.loads(grades_path.read_text())
    reviewed = json.loads((drive.OUT / "review.json").read_text())
    current = {item["id"]: item["state"] for _, item in drive.records()}
    if current != {item["id"]: item["state"] for item in reviewed}:
        raise SystemExit("Attempt states changed. Run preparation again before writing grades.")
    results = []
    for item in reviewed:
        run = item["id"]
        result = {key: item[key] for key in ("id", "task", "level", "round", "seconds", "requests")}
        if item["state"] == "void":
            result.update(grade="void", reason=item["reason"])
        else:
            grade = grades[run]["grade"]
            if grade not in {"right", "partly", "wrong", "no answer"}:
                raise SystemExit(f"Invalid grade for {run}")
            result.update(grade=grade, reason=grades[run]["reason"])
        results.append(result)

    drive.atomic_write(drive.HERE / "results.json", json.dumps(results, indent=2) + "\n")
    for item in reviewed:
        box = Path(item["host_directory"]) / ("box-" + item["id"])
        if not box.is_dir() or box.is_symlink():
            continue
        for entry in box.iterdir():
            if entry.name in {"testbed", "root", "log"}:
                continue
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--finish", type=Path, metavar="GRADES",
                        help="Write the manually reviewed grades and trim the graded boxes")
    args = parser.parse_args()
    with (drive.OUT / "driver.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.finish:
            finish(args.finish)
        else:
            prepare()


if __name__ == "__main__":
    main()
