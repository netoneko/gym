#!/usr/bin/env python3
"""answers.py OUTDIR TASKDIR HOST N RUN: asks a model N times for its first command on each task (one reply each), runs it in a fresh sandbox, and writes the outputs, in the
form meow's MEOW_AGREE reads, to OUTDIR/TASK.json; commands that change files or fail, and empty outputs, are left out. RUN gives the prompt: any recorded run of the same model."""
import json, os, sys, time
OUTDIR, taskdir, HOST, N, RUN = sys.argv[1:6]; sys.argv = ["", "/dev/null", taskdir, HOST]
here = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(here, "second.py")).read(); exec(src[:src.index("with open(OUT")])
from automaton import plain
os.makedirs(OUTDIR, exist_ok=True); log = open(os.path.join(OUTDIR, "log.jsonl"), "w")
for row in map(json.loads, open(RUN + "/rows.jsonl")):
    q = json.loads(open(f"{RUN}/{row['cond']}-r{row['rep']}-{row['task']}/requests.jsonl").readline())["request"]; good = []
    for i in range(int(N)):
        t0 = time.time(); rec = dict(task=row["task"], i=i)
        try:
            m, rec["s"] = ask([x for x in q["messages"] if x["role"] in ("system", "user")][:2], q["tools"]); calls = m.get("tool_calls") or []
            if calls:
                cmd = json.loads(calls[0]["function"]["arguments"]).get("command", ""); rec["cmd"] = cmd; ev = event(cmd, "x", 0, ())
                if ev != "change":
                    o, ok = run_in_box(row["task"], cmd); rec.update(out=o[:2000], ok=ok, wall=time.time() - t0)
                    if o and o != "<timeout>": good.append(plain(o))
        except Exception as e: rec["error"] = repr(e)[:200]
        log.write(json.dumps(rec) + "\n"); log.flush()
    json.dump(good[:1], open(f"{OUTDIR}/{row['task']}.json", "w")); json.dump(good, open(f"{OUTDIR}/{row['task']}.all.json", "w"))
