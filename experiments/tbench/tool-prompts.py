#!/usr/bin/env python3
"""tool-prompts.py DIR: DIR/system-TOOLS.txt for every combination of tools, from system.txt. bash alone stays word for word the frozen prompt."""
import os, sys
base = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "system.txt")).read()
ABOUT = {"bash": "bash, which runs a command non-interactively in the current working directory, /testbed, and returns its combined output and exit status",
         "python": "python, which runs Python source in a fresh interpreter in the current working directory, /testbed, and returns what it prints and its exit status",
         "write": "write_text, which writes text to a file exactly as given"}
def swap(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)
for combo in ("bash", "python", "bash+python", "bash+write", "python+write", "bash+python+write"):
    names, s = combo.split("+"), base
    if combo != "bash":
        s = swap(s, "You have one tool, " + ABOUT["bash"] + ".",
                 f"You have {['one tool', 'two tools', 'three tools'][len(names) - 1]}: " + "; ".join(ABOUT[n] for n in names) + ".")
        s = swap(s, "Use bash to do", "Use python to do" if names == ["python"] else "Use your tools to do")
        s = swap(s, "keep commands short and non-interactive", "keep what you run short and non-interactive")
        s = swap(s, "The last command you run must print", "The last command or code you run must print")
        if len(names) > 1:
            s = swap(s, "do not call the tool again", "do not call a tool again")
            s = swap(s, "do not call the tool at all", "do not call any tool at all")
    open(os.path.join(sys.argv[1], f"system-{combo}.txt"), "w").write(s)
