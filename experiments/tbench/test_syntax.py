"""Replays tool calls through the runner, without a model: what arrives in the file must be the bytes meant. Run it in a throwaway
sandbox (syntax-replay.sh). OLD=path of an earlier meow.py runs the same calls through that one and only prints the differences."""
import importlib.util, json, os, shlex, sys

def load(path):
    spec = importlib.util.spec_from_file_location("m" + str(abs(hash(path))), path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
TEXTS = {
    "literal backslash n": r"first\nsecond", "real newline": "first\nsecond", "both": "C:\\new\\table\nend",
    "single quote": "it's Bob's file", "double quote": 'say "hi"', "nested quotes": """say "it's 'fine'" """,
    "dollar and backtick": "$HOME $(date) `ls` ${x}", "regex": r"""^\s*"(\w+)"\s*:\s*'\d+'$""",
    "sed script": r"""s/'\([^']*\)'/"\1"/g""", "tab": "name\tvalue", "literal backslash t": r"name\tvalue",
    "unicode": "naïve café — 日本語 ✓", "percent": r"100% done, 50%d \\", "bang": r'"wow!" \!', "trailing backslashes": "end\\\\",
    "escaped json": json.dumps({"m": "it's \"ok\"", "p": "C:\\tmp"}), "carriage return": "a\r\nb", "quote run": "''''\"\"\"'\\''",
    "long": "it's \\n " * 9000, "leading dash": "-n -e", "glob": "* ? [a] {b,c} ~ # not a comment",
}
SCRIPTS = {t: {
    "quoted": f"printf %s {shlex.quote(x)} > out", "heredoc": f"cat > out <<'EOT'\n{x}\nEOT",
} for t, x in TEXTS.items()}
BAD_JSON = '{"command": "find . -name \\"*.'


def run(m, name, args, mode="", tool="bash"):
    """One tool call through Meow.run_tools: (tool result, session ended). args is the raw argument string."""
    api = m.API(MEOW_TOOL_SYNTAX=mode)
    tools = {"bash": lambda: m.BashTool(name="bash", shell="/bin/bash"), "python": lambda: m.PythonTool(), "write_text": lambda: m.WriteTextTool()}
    q = m.Queue(); mw = m.Meow(api=api, _in=q, out=m.Queue(), tools=[tools[tool]()])
    mw.run_tools([{"id": "1", "type": "function", "function": {"name": name, "arguments": args}}])
    return q.get()["content"], mw


def out():
    try:
        with open("out", "rb") as f: return f.read()
    except OSError: return None
    finally:
        if os.path.exists("out"): os.remove("out")


old = os.getenv("OLD")
m = load(old or os.path.join(here, "meow.py"))
bad = n = 0
def expect(what, ok, got=""):
    global bad, n
    n += 1
    if not ok: bad += 1; print("DIFFERS" if old else "FAIL", what, repr(got)[:200])

for t, x in TEXTS.items():
    for how, script in SCRIPTS[t].items():
        want = x.encode() + (b"\n" if how == "heredoc" else b"")
        for ascii_ in (True, False):   # \uXXXX or raw UTF-8 in the JSON: the same text
            for mode in ("", "check") if not old else ("",):
                r, _ = run(m, "bash", json.dumps({"command": script}, ensure_ascii=ascii_), mode)
                got = out(); expect(f"bash {how}, {t}, mode {mode!r}: {r[:80]!r}", got == want, got)
    if not old:
        r, _ = run(m, "python", json.dumps({"code": f"open('out','w',newline='').write({x!r})"}), "check", "python")
        got = out(); expect(f"python, {t}: {r[:80]!r}", got == x.encode(), got)
        r, _ = run(m, "write_text", json.dumps({"path": "out", "text": x}), "check", "write_text")
        got = out(); expect(f"write_text, {t}", got == x.encode(), got)
r, _ = run(m, "bash", json.dumps({"command": "echo a; echo b >&2; exit 3"})); expect("exit status", r == "a\nb\nExit status: 3", r)
r, _ = run(m, "bash", json.dumps({"command": "kill -9 $$"})); expect("killed", "137" in r or "signal 9" in r, r)
r, _ = run(m, "bash", json.dumps({"command": "echo $HOME $FOO"})); expect("environment", r.startswith(os.environ["HOME"] + "\n"), r)
if not old:
    for what, args in {"cut JSON": BAD_JSON, "a list": "[1]", "missing": "{}", "wrong type": '{"command": 1}', "unknown": '{"command": "ls", "x": 1}',
                       "bad timeout": '{"command": "ls", "timeout": "9"}', "NUL": '{"command": "a\\u0000b"}'}.items():
        r, mw = run(m, "bash", args); expect("arguments, " + what, r.startswith("Not run: ") and not mw.done(), r)
    r, _ = run(m, "bash", '{"command": "echo ok", "timeout": null}'); expect("null timeout", r.startswith("ok"), r)
    r, _ = run(m, "zsh", "{}"); expect("tool name", "no tool zsh" in r, r)
    call = lambda a: {"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "bash", "arguments": a}}]}
    expect("history of a cut call is JSON", m.sendable(call(BAD_JSON))["tool_calls"][0]["function"]["arguments"] == "{}")
    good = call('{"command": "ls"}'); expect("other history untouched", m.sendable(good) is good)
    r, mw = run(m, "bash", json.dumps({"command": "touch made\necho 'x"}), "check")
    expect("bash -n stops a half-valid script before it runs", "Not run" in r and "line 2" in r and not os.path.exists("made"), r)
    mw.run_tools([{"id": "2", "function": {"name": "bash", "arguments": json.dumps({"command": "echo 'x"})}}])
    expect("the second bad call ends the task", mw.done())
    r, _ = run(m, "bash", json.dumps({"command": "cat <<E\nx"}), "check"); expect("a warning is no error", r.startswith("bash") or r.startswith("/bin/bash") or r.startswith("x"), r)
    r, _ = run(m, "python", json.dumps({"code": "print('a\nb')"}), "check", "python"); expect("python syntax", "Not run" in r and "SyntaxError" in r, r)
    r, _ = run(m, "python", json.dumps({"code": "print(os.getcwd())"}), "check", "python"); expect("missing import", "NameError" in r and "Exit status: 1" in r, r)
    r, _ = run(m, "python", json.dumps({"code": "parse('x')"}), "check", "python"); expect("ambiguous name", "NameError" in r, r)
if not old:
    os.environ["MEOW_PY_IMPORTS"] = "1"
    def py(code):
        r, _ = run(m, "python", json.dumps({"code": code}), "", "python"); return r
    for what, code, want in [
        ("module", "print(os.path.basename('/a/b'))", "b\n"), ("two", "print(re.sub('a','b','a'), json.dumps(1))", "b 1\n"),
        ("docstring and future", '"""doc"""\nfrom __future__ import annotations\nprint(__doc__, os.sep)', "doc /\n"),
        ("name from a module", "print(Path('/a/b').name)", "b\n"), ("inside a function", "def f():\n    return math.floor(1.5)\nprint(f())", "1\n"),
        ("nothing missing", "import os as o\nprint(o.sep)", "/\n"), ("shadowed", "for os in ['x']: pass\nprint(os.upper())", "X\n"),
        ("text untouched", "print('import os\\\\n', os.sep)", "import os\\n /\n")]:
        r = py(code); expect("import, " + what, r.startswith(want), r)
    for what, code in {"unknown module": "np.zeros(1)", "ambiguous": "print(datetime.now())", "no such attribute": "os.nope()", "module called": "print(glob('*'))",
                       "shadowed and unbound": "print(os.sep)\nos = 1", "one line": "'doc'; print(os.sep)", "star": "from re import *\nprint(os.sep)"}.items():
        r = py(code); expect("no import, " + what, "Error" in r and "Exit status: 1" in r, r)
print(f"{n - bad} of {n} as expected"); sys.exit(bool(bad) and not old)
