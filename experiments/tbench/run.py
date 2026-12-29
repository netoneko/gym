#!/usr/bin/env python3
"""Gym's Harbor tasks through meow.py against a llama-server, with and without a system prompt.

run.py OUT TASKDIR MEOWDIR SERVER CONDITIONS REPS
  OUT        results directory (created)
  TASKDIR    gym's experiments/tasks (after experiments/fixtures.sh)
  MEOWDIR    directory holding meow.py and system.txt
  SERVER     http://host:port of an OpenAI-compatible llama-server
  CONDITIONS comma list of none,system
  REPS       passes over the task list; odd passes run conditions in reverse order

Each task runs in its own bwrap sandbox: read-only root, empty /home and /tmp, its own /testbed and
/logs, network shared only so meow can reach the server. The agent's result is the output of its last
bash call (meow merges stderr into it, and the trailing "Exit status" line is dropped); a run with no
bash call yields SKIP. gym's tests/test.sh then scores it. "any" re-scores every bash output, to tell
"never got it" from "got it, then ran something else".
"""
import json, os, shutil, subprocess, sys, tempfile, time

out, taskdir, meowdir, server, conds, reps = sys.argv[1:7]
conds, reps = conds.split(","), int(reps)
os.makedirs(out, exist_ok=True)
tasks = sorted(os.listdir(taskdir))
SCRATCH = os.path.abspath(os.path.join(out, "work"))
os.makedirs(SCRATCH, exist_ok=True)
TASK_TIMEOUT = int(os.getenv("TBENCH_TIMEOUT", "600"))


def box(testbed, logs, task, extra, cmd, net=False, grader=True, **kw):
    b = ["bwrap", "--tmpfs", "/", "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc",
         "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
         "--symlink", "usr/sbin", "/sbin", "--dir", "/home", "--dir", "/tmp", "--proc", "/proc",
         "--ro-bind-try", "/run/systemd/resolve", "/run/systemd/resolve",
         "--dev", "/dev", "--bind", testbed, "/testbed", "--bind", logs, "/logs",
         "--unshare-all", "--die-with-parent", "--new-session", "--chdir", "/testbed"] + (
         ["--ro-bind", os.path.join(os.path.abspath(taskdir), task), "/task"] if grader else []) + (["--share-net"] if net else []) + extra
    return subprocess.run(b + cmd, **kw)


def read_log(log):
    """meow's request log, one JSON record a line. A line that does not parse (cut off when the disk filled,
    2026-12-26) is skipped with a warning: one damaged task must not end the whole run."""
    if not os.path.exists(log):
        return []
    recs = []
    for n, line in enumerate(open(log, errors="replace"), 1):
        try:
            recs.append(json.loads(line))
        except ValueError:
            print(f"warning: {log}:{n}: unparseable log line ({len(line)} bytes) skipped", file=sys.stderr)
    return recs


def outputs(log):
    """Every bash result the agent saw, in order, without meow's trailer: collected over all turn requests (a
    compaction rewrites older ones out of later histories), each at its first, uncut appearance."""
    allrecs = read_log(log)
    recs = [r for r in allrecs if r.get("kind", "turn") == "turn"]
    seen, msgs = set(), []
    for r in recs:
        for m in r["request"].get("messages", []):
            if m.get("role") == "tool" and m.get("tool_call_id") and m["tool_call_id"] not in seen:
                seen.add(m["tool_call_id"]); msgs.append(m)
    res = []
    for m in msgs:
        if m.get("role") == "tool" and m.get("tool_call_id"):
            c = m.get("content") or ""
            for tail in ("\nKilled by signal", "\nExit status:"):
                i = c.rfind(tail)
                if i >= 0:
                    c = c[:i]
            res.append(c.strip())
    return recs, res, [r for r in allrecs if r.get("kind", "turn").startswith("compact")]


def score(testbed, logs, task, stdout):
    with open(os.path.join(logs, "agent", "stdout"), "w") as f:
        f.write(stdout + "\n")
    box(testbed, logs, task, [], ["bash", "/task/tests/test.sh"], capture_output=True, timeout=60)
    try:
        return int(open(os.path.join(logs, "verifier", "reward.txt")).read().strip())
    except Exception:
        return 0


def one(cond, rep, task):
    testbed, logs = tempfile.mkdtemp(prefix="tb-", dir=SCRATCH), tempfile.mkdtemp(prefix="tl-", dir=SCRATCH)
    os.makedirs(os.path.join(logs, "agent")); os.makedirs(os.path.join(logs, "verifier"))
    box(testbed, logs, task, [], ["bash", "/task/environment/setup.sh"], check=True, capture_output=True)
    snapshot = sorted(os.listdir(testbed))
    instruction = " ".join(open(os.path.join(taskdir, task, "instruction.md")).read().split())
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/home/meow", "SHELL": "/bin/bash",
           "LANG": "C.UTF-8", "OPENAI_API_KEY": "none", "OPENAI_HOST": server, "OPENAI_MODEL": "lfm3",
           "OPENAI_BASE_PATH": "v1/chat/completions", "MEOW_LOG": "/logs/agent/requests.jsonl",
           "MEOW_MAX_REQUESTS": os.getenv("TBENCH_MAX_REQUESTS", "20"),
           "MEOW_TOOL_TIMEOUT": os.getenv("TBENCH_TOOL_TIMEOUT", "0"),
           "MEOW_STOP_CHECKED": os.getenv("TBENCH_STOP_CHECKED", "0"),
           "MEOW_VERIFY": os.getenv("TBENCH_VERIFY", "0"),
           "MEOW_AGREE": f"/meow/{os.environ['TBENCH_AGREE']}/{task}.json" if os.getenv("TBENCH_AGREE") else "",
           "MEOW_THINK": os.getenv("TBENCH_THINK", ""),
           "MEOW_TOOL_SYNTAX": os.getenv("TBENCH_TOOL_SYNTAX", ""),
           "MEOW_TOOLS": os.getenv("TBENCH_TOOLS", ""),
           "MEOW_PY_IMPORTS": os.getenv("TBENCH_PY_IMPORTS", "0"),
           "MEOW_SYNTAX_RETRIES": os.getenv("TBENCH_SYNTAX_RETRIES", "1"),
           "MEOW_BRANCH": os.getenv("TBENCH_BRANCH", "0"),
           "MEOW_TOOL_MAX_CHARS": os.getenv("TBENCH_TOOL_MAX_CHARS", "0")}
    # cond: none | system, optionally -sum<N> / -bg<N> (compaction mode and trigger in tokens)
    base, _, comp = cond.partition("-")
    if base == "system":
        env["MEOW_SYSTEM"] = "/meow/" + os.environ.get("TBENCH_SYSTEM_NAME", "system.txt")
    if comp:
        mode = "bg" if comp.startswith("bg") else "summary"
        env["MEOW_COMPACT_MODE"] = mode
        env["MEOW_COMPACT_AT"] = comp.lstrip("sumbg")
    t0 = time.time()
    try:
        p = box(testbed, logs, task, ["--ro-bind", os.path.abspath(meowdir), "/meow"], ["python3", "/meow/meow.py"], net=True, grader=False,
                input=instruction + "\n", text=True, capture_output=True, env=env, timeout=TASK_TIMEOUT)
        rc, transcript = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        rc, transcript = "timeout", (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
    wall = time.time() - t0
    allrecs = read_log(os.path.join(logs, "agent", "requests.jsonl"))
    recs, outs, compacts = outputs(os.path.join(logs, "agent", "requests.jsonl"))
    last = outs[-1] if outs else "SKIP"
    reward = score(testbed, logs, task, last)
    any_reward = reward or max([score(testbed, logs, task, o) for o in outs[:-1]] or [0])
    timings = [r["response"].get("timings", {}) for r in recs]
    usage = [r["response"].get("usage", {}) for r in recs]
    row = {"cond": cond, "rep": rep, "task": task, "instruction": instruction, "exit": rc, "wall_s": wall,
           "requests": len(recs), "bash_calls": len(outs), "result": last[:400], "reward": reward,
           "reward_any": any_reward, "testbed_before": snapshot,
           "prompt_tokens": sum(u.get("prompt_tokens", 0) for u in usage),
           "completion_tokens": sum(u.get("completion_tokens", 0) for u in usage),
           "cache_n": sum(t.get("cache_n", 0) for t in timings),
           "prompt_n": sum(t.get("prompt_n", 0) for t in timings),
           "prompt_ms": sum(t.get("prompt_ms", 0) for t in timings),
           "predicted_n": sum(t.get("predicted_n", 0) for t in timings),
           "predicted_ms": sum(t.get("predicted_ms", 0) for t in timings),
           "model_s": sum(r["latency_s"] for r in recs),
           "compactions": sum(1 for r in compacts if r["kind"] in ("compact", "compact-switch")),
           "compact_s": sum(r["latency_s"] for r in compacts if r["kind"] != "compact-switch"),
           "compact_wait_s": sum(r["request"].get("wait_s", 0) for r in compacts if r["kind"] == "compact-switch"),
           "compact_records": [{"kind": r["kind"], "latency_s": r["latency_s"],
                                **{k: v for k, v in r["request"].items() if k in ("wait_s", "summary_s", "prefill_s", "error")},
                                **{k: (r["response"].get("timings") or {}).get(k) for k in ("cache_n", "prompt_n", "predicted_n")}}
                               for r in compacts],
           "rejects": [r["response"]["rejected"] for r in allrecs if r.get("kind") == "tool-reject"],
           "imports_added": [a for r in allrecs if r.get("kind") == "tool-imports" for a in r["response"]["added"]],
           "retries_ok": sum(1 for r in allrecs if r.get("kind") == "tool-retry"),
           "http_errors": sum(1 for r in recs if r.get("status") != 200),
           "compact_out_tokens": sum((r["response"].get("usage") or {}).get("completion_tokens", 0) for r in compacts),
           "max_context": max([(r["response"].get("usage") or {}).get("prompt_tokens", 0)
                               + (r["response"].get("usage") or {}).get("completion_tokens", 0) for r in recs] or [0]),
           "per_request": [{"latency_s": r["latency_s"], **{k: t.get(k) for k in
                            ("cache_n", "prompt_n", "prompt_ms", "predicted_n", "predicted_ms", "steps")}}
                           for r, t in zip(recs, timings)]}
    d = os.path.join(out, f"{cond}-r{rep}-{task}")
    os.makedirs(d)
    if os.path.exists(os.path.join(logs, "agent", "requests.jsonl")):
        shutil.copy(os.path.join(logs, "agent", "requests.jsonl"), d)
    open(os.path.join(d, "transcript.txt"), "w").write(transcript)
    shutil.rmtree(testbed); shutil.rmtree(logs)
    return row


with open(os.path.join(out, "rows.jsonl"), "a") as f:
    for rep in range(reps):
        for cond in (conds if rep % 2 == 0 else conds[::-1]):
            for task in tasks:
                row = one(cond, rep, task)
                f.write(json.dumps(row) + "\n"); f.flush()
                print(f"{cond:6} r{rep} {task:9} reward={row['reward']} any={row['reward_any']} "
                      f"req={row['requests']} bash={row['bash_calls']} wall={row['wall_s']:.1f}s "
                      f"cache={row['cache_n']}/{row['prompt_tokens']} out={row['completion_tokens']} "
                      f"ctx={row['max_context']} compact={row['compactions']} wait={row['compact_wait_s']:.1f}s",
                      flush=True)
