#!/usr/bin/env python3
"""second.py OUT.jsonl TASKDIR HOST RUN...: for each recorded run whose task ended on a printed answer (automaton: answered or again), ask the model once more
in a fresh conversation and a fresh sandbox, and compare. Four ways: "same" (the request again), "other" (told the first command, asked for a different one),
"blind" (asked to use other tools, not told the first command), "judge" (shown command and output, asked if it is right; yes or no)."""
import http.client, json, os, re, shutil, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, "../tbench"))
from automaton import event, step
OUT, taskdir, HOST, runs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
src = open(os.path.join(here, "../tbench/run.py")).read(); sys.argv = ["run.py", tempfile.mkdtemp(), taskdir, here, "x", "system", "1"]
exec(src[:src.index("def one(")])
norm = lambda s: "\n".join(sorted(re.sub(r"\s+", " ", re.sub(r"(^|\s)(\./|/testbed/?)", r"\1", l)).strip() for l in s.strip().split("\n")))   # order, spacing and path prefix aside


def ask(messages, tools, **kw):
    t = time.time(); c = http.client.HTTPConnection(HOST, timeout=120)
    c.request("POST", "/v1/chat/completions", json.dumps({"messages": messages, **({"tools": tools} if tools else {}), "max_tokens": 1200, **kw}), {"Content-Type": "application/json"})
    r = json.loads(c.getresponse().read()); return r["choices"][0]["message"], time.time() - t


def run_in_box(task, cmd):
    tb, lg = tempfile.mkdtemp(), tempfile.mkdtemp(); os.makedirs(lg + "/agent"); os.makedirs(lg + "/verifier")
    try:
        box(tb, lg, task, [], ["bash", "/task/environment/setup.sh"], check=True, capture_output=True)
        try: out = box(tb, lg, task, [], ["env", "-i", "PATH=/usr/local/bin:/usr/bin:/bin", "HOME=/home/meow", "/bin/bash", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20).stdout.decode(errors="replace").strip()
        except (subprocess.TimeoutExpired, ValueError): out = "<timeout>"
        return out, bool(score(tb, lg, task, out))
    finally: shutil.rmtree(tb, ignore_errors=True); shutil.rmtree(lg, ignore_errors=True)


with open(OUT, "a") as f:
    for run in runs:
        for row in map(json.loads, open(run + "/rows.jsonl")):
            q = [json.loads(l) for l in open(f"{run}/{row['cond']}-r{row['rep']}-{row['task']}/requests.jsonl")]; q = [x for x in q if x.get("kind", "turn") == "turn" and x["response"].get("choices")]
            if not q: continue
            M = q[-1]["request"]["messages"]; cmds = {c["id"]: json.loads(c["function"]["arguments"]).get("command", "") for m in M for c in m.get("tool_calls") or []}; st, seen, last = "start", set(), None
            for m in M:
                if m["role"] != "tool": continue
                s = str(m["content"]); x = re.search(r"\n?Exit status: (-?\d+)", s); o = (s[:x.start()] if x else s).strip(); c = cmds.get(m["tool_call_id"], ""); st = step(st, event(c, o, int(x[1]) if x else None, seen)); seen.add((c.strip(), o)); last = (c, o)
            if st not in ("answered", "again"): continue
            base = [m for m in M if m["role"] in ("system", "user")][:2]; tools = q[0]["request"].get("tools"); req = base[-1]["content"]; rec = dict(run=run, task=row["task"], reward=row["reward"], cmd=last[0], out=last[1][:2000], wall=row["wall_s"])
            for way, text in (("same", req), ("other", f"{req}\n\nSomeone already ran this:\n{last[0]}\nIt may be wrong. Solve the task with a different command."), ("blind", f"{req}\n\nUse a less common command or tool than the obvious one.")):
                try:
                    m, dt = ask(base[:-1] + [{"role": "user", "content": text}], tools, tool_choice="required"); c = json.loads(m["tool_calls"][0]["function"]["arguments"]).get("command", ""); o, ok = run_in_box(row["task"], c)
                    rec[way] = dict(cmd=c, agree=norm(o) == norm(last[1]), ok=ok, s=dt)
                except Exception as e: rec[way] = dict(error=repr(e)[:200])
            try:
                m, dt = ask([{"role": "user", "content": f"Task: {req}\n\nCommand: {last[0]}\nOutput:\n{last[1][:3000]}\n\nDoes this output fully and correctly answer the task? Reply with only yes or no."}], None, max_tokens=5); rec["judge"] = dict(agree="yes" in (m.get("content") or "").lower(), s=dt)
            except Exception as e: rec["judge"] = dict(error=repr(e)[:200])
            f.write(json.dumps(rec) + "\n"); f.flush()
