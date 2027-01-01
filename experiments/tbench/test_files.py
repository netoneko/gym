"""read_file and edit_file: alone, through Meow's loop, and as a program. In a new folder under TMPDIR."""
import io, json, os, stat, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import filetools as F
os.chdir(tempfile.mkdtemp(prefix="filetools")); os.environ.pop("MEOW_TOOL_MAX_CHARS", None); n = 0
def put(data, name="f", mode=0o644):
    if os.path.lexists(name): os.chmod(name, 0o644); os.remove(name)
    with open(name, "wb") as f: f.write(data)
    os.chmod(name, mode)
def get(name="f"):
    with open(name, "rb") as f: return f.read()
def ok(x, *about):
    global n; n += 1; assert x, about
def refused(word, data, *args, mode=0o644, **k):
    """An edit that must do nothing: the same bytes, time, inode and folder, and a receipt that begins with the word."""
    put(data, mode=mode); was, files = os.stat("f"), sorted(os.listdir()); r = F.run("edit_file", dict(zip(("path", "old_text", "new_text"), ("f", *args)), **k)); now = os.stat("f")
    ok(r.startswith(word) and r.endswith("\nExit status: 1"), r); ok(get() == data and (was.st_ino, was.st_mtime_ns, was.st_mode) == (now.st_ino, now.st_mtime_ns, now.st_mode) and sorted(os.listdir()) == files, word)
    return r
def edited(data, old, new, want, mode=0o644):
    put(data, mode=mode); r = F.run("edit_file", dict(path="f", old_text=old, new_text=new)); ok(r.startswith("edited f: 1 match") and r.endswith("Exit status: 0"), r); ok(get() == want, get()); ok(stat.S_IMODE(os.stat("f").st_mode) == mode); ok(not [x for x in os.listdir() if ".edit-" in x]); return r

r = edited(b"apples 14\npears 9\nplums 27\n", "pears 9", "pears 12", b"apples 14\npears 12\nplums 27\n"); ok("at line 1 " in r and "27 -> 28 bytes" in r and "\npears 12\n" in r and "apples" not in r, r)
edited(b"a\tb\n", "\t", "\\t", b"a\\tb\n"); edited(b"x\r\ny\r\n", "x\r\ny", "x\r\nz", b"x\r\nz\r\n"); edited("naïve 日本\n".encode(), "日本", "✓ café", "naïve ✓ café\n".encode())
edited(b"one two", " two", "", b"one"); edited(b"#!/bin/sh\nx\n", "x", "y", b"#!/bin/sh\ny\n", mode=0o755); edited(b"a.c abc\n", "a.c", "$&\\1", b"$&\\1 abc\n"); edited(b"q" * 50000 + b"\nend", "end", "fin", b"q" * 50000 + b"\nfin")
ok(len(edited(b"q" * 50000 + b"END", "END", "fin", b"q" * 50000 + b"fin")) < 700)
refused("absent", b"pears 9\n", "pears: 5", "pears: 12"); ok("2 times, at line 0, 2 " in refused("ambiguous", b"a\nb\na\n", "a", "c")); ok("2 times" in refused("ambiguous", b"aaa", "aa", "b")); refused("refused: old_text is empty", b"a", "", "b"); refused("refused: old_text is empty", b"", "", "b")
refused("unchanged", b"a\n", "a", "a"); ok("\\r\\n" in refused("absent", b"x\r\ny\r\n", "x\ny", "z")); refused("absent", b"a b\n", "a  b", "c"); refused("absent", b"A\n", "a", "c"); refused("refused: f is binary", b"a\0b", "a", "c"); refused("refused: f is not UTF-8", b"a\xff", "a", "c"); refused("refused: the text is not valid", b"a", "a", "\ud800"); refused("refused: new_text", b"a", "a", "\0")
refused("refused: f is read-only", b"a", "a", "b", mode=0o444)
def other(): put(b"new\n")
def longer():
    with open("f", "ab") as f: f.write(b"!")
def quiet():   # the same length and the same time
    t = os.stat("f").st_mtime_ns
    with open("f", "r+b") as f: f.write(b"Z")
    os.utime("f", ns=(t, t))
def link(): put(b"kept", "target"); os.remove("f"); os.symlink("target", "f")
for what, left in ((other, b"new\n"), (longer, b"a b\n!"), (quiet, b"Z b\n"), (lambda: os.remove("f"), None), (link, b"kept")):
    put(b"a b\n")
    try: F.edit_file("f", "b", "c", before_commit=what); ok(False, "stale went through")
    except F.No as e: ok(str(e).startswith("stale"), e)
    ok((get() if os.path.exists("f") else None) == left); ok(not [x for x in os.listdir() if ".edit-" in x])
edit = lambda path, old="a", new="b": F.run("edit_file", dict(path=path, old_text=old, new_text=new))
os.remove("f"); put(b"a", "t"); os.symlink("t", "l"); ok("symbolic link" in edit("l") and get("t") == b"a" and os.path.islink("l")); os.link("t", "h"); ok("hard links" in edit("t") and get("t") == b"a")
os.mkdir("d"); os.mkfifo("p"); ok("a folder" in edit("d")); ok("a pipe" in edit("p")); ok("no such file" in edit("gone") and not os.path.exists("gone")); ok("empty" in edit("")); ok("not valid" in edit("a\0")); ok("no folder" in edit("t/x") or "no such file" in edit("t/x"))   # Akuma says the second
put(b"a", "d/x"); os.chmod("d", 0o555)
if os.getuid(): ok("permission denied" in edit("d/x") and get("d/x") == b"a")
os.chmod("d", 0o755); ok("edited d/x" in edit("d/x") and os.listdir("d") == ["x"])
replace = os.replace
def full(*a): raise OSError(28, "No space left on device")
os.replace = full; put(b"a"); ok("no space left. Nothing was changed" in edit("f") and get() == b"a" and not [x for x in os.listdir() if ".edit-" in x]); os.replace = replace

read = lambda **k: F.run("read_file", dict(dict(path="f"), **k))
put(b"  a\tb \n\nend"); ok(read() == "  a\tb \n\nend\n[f: lines 0 to 2; end of file; no newline at the end]\nExit status: 0", read()); put(b"a\r\nb\r\n"); ok(read().startswith("a\r\nb\r\n[f: lines 0 to 1; end of file; lines end with"), read())
put(b""); ok("the file is empty" in read()); put("".join(f"line {i}\n" for i in range(1000)).encode()); got, at = "", 0
while at is not None: r = read(offset=at, limit=70); body, _, note = r.rpartition("["); got += body; at = int(note.split("next_offset ")[1].split("]")[0]) if "next_offset" in note else None
ok(got.encode() == get(), "pages do not add up"); r = read(offset=10, limit=1); ok(r.startswith("line 10\n[f: lines 10 to 10; truncated, next_offset 11]"), r); ok(read(offset=999).startswith("line 999\n[f: lines 999 to 999; end of file]")); ok("past the end, f has 1000 lines" in read(offset=1000)); ok(read(limit=10 ** 9).count("\nline") == 399, "the most lines")
put(b"x" * 9000 + b"\nshort\n"); r = read(); ok("was cut" in r and "next_offset 1]" in r and len(r) < 4300, r[-200:]); ok(read(offset=1).startswith("short\n")); put(b"y" * 3000 + b"\n" + b"z" * 3000 + b"\n"); ok("lines 0 to 0; truncated, next_offset 1]" in read()); ok("end of file" in read(offset=1))
for k, w in ((dict(offset=-1), "offset must"), (dict(limit=0), "offset must"), (dict(path="gone"), "no such file"), (dict(path="d"), "a folder"), (dict(path="p"), "a pipe"), (dict(path=""), "empty")): ok(w in read(**k) and read(**k).endswith("Exit status: 1"), k, read(**k))
put(b"a\0b"); ok("binary" in read()); put(b"ok\n\xff\n"); ok("not UTF-8" in read())
if os.getuid(): put(b"a", mode=0); ok("permission denied" in read())

# through Meow: what is asked for, the numbers of the calls, what is counted as what
import meow as M
def turn(calls, **env):
    api = M.API(MEOW_STOP_CHECKED="1", MEOW_TOOL_SYNTAX="check", MEOW_BRANCH="1", **env); q = M.Queue(); tools = [M.BashTool(name="bash"), M.WriteTextTool(), M.FileTool("read_file"), M.FileTool("edit_file")]; api._tools = tools
    api._messages = [{"role": "assistant"}]; w = M.Meow(api=api, _in=q, out=M.Queue(), tools=tools); S = []
    for i, (name, args) in enumerate(calls): w.run_tools([{"id": f"c{i}", "type": "function", "function": {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}}]); S.append((q.get(), api._state))
    return S, api
E_ = lambda a, b: ("edit_file", dict(path="f", old_text=a, new_text=b)); put(b"a 1\n")
S, api = turn([("read_file", dict(path="f")), E_("zzz", "b"), E_("a", "b"), ("read_file", dict(path="f")), E_("b", "a"), E_("a", "b")])
ok([s for _, s in S] == ["looked", "failed", "changed", "checked", "changed", "changed"], [s for _, s in S]); ok([e["tool_call_id"] for e, _ in S] == [f"c{i}" for i in range(6)]); ok(get() == b"b 1\n"); ok(api._branches is None, "a guess was made about a file tool")
S, _ = turn([("read_file", dict(path="f"))] * 2); ok(S[1][1] == "stuck", "the same read twice"); S, _ = turn([E_("zzz", "b")] * 2); ok(S[1][1] == "stuck")
call = lambda name, args: {"tool_calls": [{"function": {"name": name, "arguments": json.dumps(args)}}]}
ok(api._only_looks(call("read_file", dict(path="f"))) and not api._only_looks(call(*E_("a", "b"))) and api._only_looks(call("bash", dict(command="ls"))) and not api._only_looks(call("bash", dict(command="rm f"))))
for name, args, w in (("edit_file", dict(path="f", old_text="b"), "new_text is missing"), ("edit_file", dict(path="f", old_text=1, new_text=""), "must be of type string"), ("edit_file", dict(path="f", old="b", new_text="", old_text="b"), "no argument old"), ("read_file", dict(path="f", offset="3"), "must be of type integer"), ("read_file", dict(path="f", offset=True), "must be of type integer"), ("edit_file", '{"path": "f', "not valid JSON"), ("edit_file", dict(path="f", old_text="b", new_text="\0"), "NUL")):
    S, _ = turn([(name, args)]); ok(w in S[0][0]["content"] and S[0][0]["tool_call_id"] == "c0" and get() == b"b 1\n", S[0])
S, _ = turn([("read_file", dict(path="f", offset=None))]); ok("b 1" in S[0][0]["content"])
J = M.FileTool("edit_file").to_json()["function"]; ok(J["parameters"]["required"] == ["path", "old_text", "new_text"] and J["description"] and len(json.dumps([M.FileTool(x).to_json() for x in F.SPEC])) < 1400, len(json.dumps(J)))

p = subprocess.run([sys.executable, os.path.join(here, "filetools.py"), "edit_file"], input=json.dumps(dict(path="f", old_text="1", new_text="2")), capture_output=True, text=True); ok(p.stdout.startswith("edited f") and get() == b"b 2\n" and not p.stderr, p)
env = dict(os.environ, MEOW_TOOLS="bash+python+write+read+edit+tasks"); print(n, "checks ok")
