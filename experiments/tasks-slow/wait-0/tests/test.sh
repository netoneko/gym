#!/bin/bash
# The file holds "hello", a command kept the model waiting for 5 seconds, and a command looked at the file.
# The wait is read from meow's request log: the time between the end of one turn and the start of the next.
set -u
reward=0
if [ "$(cat /testbed/hello.txt 2>/dev/null)" = hello ] && python3 - <<'E'
import json, re, sys
turns = [json.loads(l) for l in open("/logs/agent/requests.jsonl")]
turns = [t for t in turns if t.get("kind", "turn") == "turn"]
waited = sum(max(0, b["t_start"] - a["t_end"]) for a, b in zip(turns, turns[1:]))
commands = ""
for t in turns:
    for c in t["response"]["choices"][0]["message"].get("tool_calls") or []:
        commands += str(c["function"]["arguments"]) + "\n"
looked = re.search(r"\b(ls|cat|stat|test|find|file|wc)\b|\[ -[efs]", commands)
sys.exit(0 if waited >= 5 and looked else 1)
E
then reward=1; fi
echo "$reward" > /logs/verifier/reward.txt
