#!/usr/bin/env python3
"""replay.py OUT.jsonl TASKDIR RUN...: runs each recorded agent's commands again, one by one, in a fresh sandbox, and grades the task after every one.
Writes one line a run: for each command its event, the automaton's state after it, whether the task was solved at that point, and the time of the turn that wrote it."""
import json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, "../tbench"))
from automaton import event, step
OUT, taskdir, runs = sys.argv[1], sys.argv[2], sys.argv[3:]
src = open(os.path.join(here, "../tbench/run.py")).read(); argv, sys.argv = sys.argv, ["run.py", tempfile.mkdtemp(), taskdir, here, "x", "system", "1"]
exec(src[:src.index("def one(")])   # box(), score(): the harness's own


def one(job):
    run, row = job; task = row["task"]; d = f"{run}/{row['cond']}-r{row['rep']}-{task}/requests.jsonl"
    if not os.path.exists(d): return None
    turns = [r for r in map(json.loads, open(d)) if r.get("kind", "turn") == "turn" and r["response"].get("choices")]
    results = {m["tool_call_id"]: m["content"] for t in turns for m in t["request"]["messages"] if m.get("role") == "tool" and m.get("tool_call_id")}
    tb, lg = tempfile.mkdtemp(), tempfile.mkdtemp(); os.makedirs(lg + "/agent"); os.makedirs(lg + "/verifier")
    box(tb, lg, task, [], ["bash", "/task/environment/setup.sh"], check=True, capture_output=True)
    state, seen, steps = "start", set(), []; first = bool(score(tb, lg, task, "SKIP"))
    for t in turns:
        m = t["response"]["choices"][0]["message"]; calls = m.get("tool_calls") or []; cost = t["latency_s"]
        for c in calls:
            a = c["function"]["arguments"]
            try: cmd = (json.loads(a) if isinstance(a, str) else a).get("command", "")
            except ValueError: cmd = ""
            said = str(results.get(c["id"], "")); x = re.search(r"\n?Exit status: (-?\d+)", said); status = int(x[1]) if x else None; text = (said[:x.start()] if x else said).strip()
            try: p = box(tb, lg, task, [], ["env", "-i", "PATH=/usr/local/bin:/usr/bin:/bin", "HOME=/home/meow", "/bin/bash", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20); now = p.stdout.decode(errors="replace").strip()
            except (subprocess.TimeoutExpired, ValueError): now = ""
            ev = event(cmd, text, status, seen); seen.add((cmd.strip(), text)); state = step(state, ev)
            steps.append(dict(cmd=cmd[:300], event=ev, state=state, solved=bool(score(tb, lg, task, now)), same=now == text, cost=cost, tokens=t["response"]["usage"]["completion_tokens"])); cost = 0
        if not calls: steps.append(dict(cmd=None, event="say", state=step(state, "say"), solved=steps[-1]["solved"] if steps else first, cost=cost, tokens=t["response"]["usage"]["completion_tokens"], same=True))
    shutil.rmtree(tb, ignore_errors=True); shutil.rmtree(lg, ignore_errors=True)
    return dict(run=os.path.basename(run), model="ministral" if "inistral" in run else "lfm3", task=task, rep=row["rep"], reward=row["reward"], any=row["reward_any"], exit=row["exit"], wall=row["wall_s"], steps=steps)


jobs = [(r, row) for r in runs for row in map(json.loads, open(r + "/rows.jsonl")) if row["cond"].startswith("system") and row["task"] in tasks]
with ThreadPoolExecutor(4) as ex, open(OUT, "w") as f:
    for x in ex.map(one, jobs):
        if x: f.write(json.dumps(x) + "\n")
