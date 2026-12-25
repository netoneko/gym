#!/usr/bin/env python3
# meow-launch.py RUNDIR PROMPT: run meow.py (GLM via z.ai) in a bwrap sandbox; the key goes only into the child's env.
import os, sys, subprocess, time, json
run, prompt = sys.argv[1], sys.argv[2]
env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/home/meow", "SHELL": "/bin/bash", "LANG": "C.UTF-8",
       "MEOW_LOG": f"{run}/requests.jsonl", "MEOW_MAX_REQUESTS": "60",
       "OPENAI_API_KEY": open(os.path.expanduser("~/.akuma/z.ai/token")).read().strip()}
cmd = ["bwrap", "--ro-bind", "/", "/", "--tmpfs", "/home", "--tmpfs", "/tmp", "--dir", "/home/meow",
       "--bind", run, run, "--proc", "/proc", "--dev", "/dev", "--unshare-all", "--share-net",
       "--die-with-parent", "--new-session", "--chdir", run, "python3", f"{run}/meow.py"]
t0 = time.time()
with open(f"{run}/transcript.txt", "w") as out:
    try:
        p = subprocess.run(cmd, input=prompt + "\n", text=True, stdout=out, stderr=subprocess.STDOUT, env=env, timeout=1800)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        rc = "timeout"
json.dump({"prompt": prompt, "exit": rc, "wall_s": time.time() - t0, "started": t0}, open(f"{run}/run.json", "w"))
print("exit", rc, "wall", round(time.time() - t0, 1))
