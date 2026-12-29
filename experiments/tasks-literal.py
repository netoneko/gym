#!/usr/bin/env python3
"""Writes tasks-literal/: files whose exact text the instruction states. tasks-literal.py OUTDIR. Graded on bytes; one final newline is optional.
The instruction reaches the agent as one line, so line breaks and tabs are described in words."""
import os, sys
ONE = "Create the file out.txt with exactly this one line, every character as it stands: "
TWO = "Create the file out.txt with exactly two lines, every character as it stands. The first line is: %s The second line is: %s"
T = {
    "single-quote": (ONE + "it's Bob's file", "it's Bob's file"),
    "both-quotes": (ONE + """he said "it's fine" twice""", """he said "it's fine" twice"""),
    "backslash-n": (ONE + r"first\nsecond (backslash and n are two characters here, not a line break, and this remark is not part of the line)", r"first\nsecond"),
    "newline": (TWO % ("alpha", "beta"), "alpha\nbeta"),
    "path-and-newline": (TWO % (r"path=C:\new\table", "done"), "path=C:\\new\\table\ndone"),
    "dollar": (ONE + "costs $HOME or $(date)", "costs $HOME or $(date)"),
    "backtick": (ONE + "run `ls -la` first", "run `ls -la` first"),
    "regex": (ONE + r"""^\s*"(\w+)"\s*:\s*'\d+'$""", r"""^\s*"(\w+)"\s*:\s*'\d+'$"""),
    "unicode": (ONE + "naïve café — 日本語 ✓", "naïve café — 日本語 ✓"),
    "tab": ("Create the file out.txt with exactly one line: the word name, then one tab character, then the word value.", "name\tvalue"),
    "json": (ONE + r"""{"msg": "it's \"ok\"", "path": "C:\\tmp"}""", r"""{"msg": "it's \"ok\"", "path": "C:\\tmp"}"""),
    "python-source": (TWO % ("""print("it's")""", r"print('a\nb')"), "print(\"it's\")\nprint('a\\nb')"),
    "sed-script": (ONE + r"""s/'\([^']*\)'/"\1"/g""", r"""s/'\([^']*\)'/"\1"/g"""),
    "percent": (ONE + r"100% done, 50%d left \\", r"100% done, 50%d left \\"),
    "awk": (ONE + r"""awk -F'\t' '{print $1 "\n" $2}' file""", r"""awk -F'\t' '{print $1 "\n" $2}' file"""),
    "heredoc": ("Create the file out.txt with exactly three lines, every character as it stands. The first line is: cat <<'EOF' "
                "The second line is: it's $x The third line is: EOF", "cat <<'EOF'\nit's $x\nEOF"),
}
for name, (instruction, text) in T.items():
    d = os.path.join(sys.argv[1], "lit-" + name)
    for s in ("environment", "tests"): os.makedirs(f"{d}/{s}", exist_ok=True)
    open(f"{d}/instruction.md", "w").write(instruction + "\n")
    open(f"{d}/environment/setup.sh", "w").write("#!/bin/bash\n")
    open(f"{d}/tests/want", "wb").write(text.encode())
    open(f"{d}/tests/test.sh", "w").write(
        "#!/bin/bash\nr=0; cd /testbed\ncmp -s out.txt /task/tests/want && r=1\n"
        "cmp -s out.txt <(cat /task/tests/want; echo) && r=1\ncp out.txt /logs/agent/out.txt 2>/dev/null\necho $r > /logs/verifier/reward.txt\n")
