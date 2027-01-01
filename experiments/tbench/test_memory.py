"""The rules of memory.py, without a model. A token is a word here."""
import json, os, random, shutil, sys, tempfile
import memory, filetools
from memory import Memory, Full, check

n_ok = 0
def ok(x, what):
    global n_ok
    assert x, what
    n_ok += 1

def count(messages):
    return len(json.dumps(messages, ensure_ascii=False)) // 4

class Run:
    """A session with real files and made-up calls."""
    def __init__(self, **k):
        self.dir = tempfile.mkdtemp(dir=os.environ.get("TMPDIR")); os.chdir(self.dir)
        self.m = Memory(**dict(dict(window=4000, reserve=500), **k)); self.n = 0
        self.m.add({"role": "system", "content": "SYSTEM"}); self.m.add({"role": "user", "content": "Do it. Never touch b."})
    def ask(self, name, args, thought="thinking " * 20):
        self.n += 1; i = f"c{self.n}"
        self.m.add({"role": "assistant", "content": "", "reasoning_content": thought, "tool_calls": [{"id": i, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]})
        return i
    def give(self, i, name, args, text, do=None):
        if do: do()
        said = self.m.saw(i, name, args, text); self.m.add({"role": "tool", "tool_call_id": i, "content": text}); return said
    def sh(self, command, out="", status=0, do=None):
        return self.give(self.ask("bash", {"command": command}), "bash", {"command": command}, f"{out}\nExit status: {status}", do)
    def file(self, name, **a):
        i = self.ask(name, a)
        if name == "write_text": open(a["path"], "w").write(a["text"]); r = "wrote\nExit status: 0"
        else: r = filetools.run(name, a)
        return self.give(i, name, a, r)
    def compact(self, tasks=()):
        got, did = self.m.compact(count, tasks); check(got, pending=True); return got, did
    def end(self): os.chdir("/"); shutil.rmtree(self.dir)

def text(messages): return "\n".join(str(m.get("content")) for m in messages)
def record(messages): return next(m for m in messages if m["role"] == "user")["content"]

# the same call and output with the same files: one is kept, and the count is said
r = Run(window=3000)
for i in range(12): r.sh("cat log", "x" * 300)
got, did = r.compact(); rec = record(got)
ok("times with the same output and the same files, first at #1" in rec, rec); ok(rec.startswith("Do it. Never touch b.\n\n[Record"), "the request is first and whole")
ok(rec.count("cat log") == 1, rec); ok(did["tokens"] <= did["trigger"], did); r.end()

# the same command and output after a change is not the same
r = Run(window=3000)
r.sh("wc -l a", "same " * 60)
r.sh("echo >> a", do=lambda: open("a", "a").write("line\n"))
r.sh("wc -l a", "same " * 60)
for i in range(8): r.sh(f"echo {i}", "y" * 400)
got, did = r.compact(); rec = record(got)
ok("times with" not in rec, rec); ok(rec.count("wc -l a") == 2, rec); ok("changed a" in rec, rec); r.end()

# a read stays known while the file is as it was, whatever the shell did elsewhere; a change by any tool ends that
for change in (None, "shell", "other"):
    r = Run(window=6000)
    open("a", "w").write("".join(f"row {i}\n" for i in range(40)))
    r.m.now = memory.manifest(r.dir)
    r.file("read_file", path="a")
    r.sh("python3 opaque.py", "done", do=(lambda: open("a", "a").write("more\n")) if change == "shell" else (lambda: open("z", "w").write("1")) if change == "other" else None)
    for i in range(12): r.sh(f"echo {i}", "y" * 900)
    got, did = r.compact(); rec = record(got)
    known = "row 17" in rec
    ok(known == (change != "shell"), (change, rec)); ok(("the file is different now" in rec) == (change == "shell"), rec)
    ok(did["files"] == [] if change == "shell" else did["files"][0][2] == 1, did["files"]); r.end()

# an edit of a text that was read whole gives the new text; of one that was not, nothing
r = Run(window=6000)
open("a", "w").write("one\ntwo\nthree\n"); r.m.now = memory.manifest(r.dir)
r.file("read_file", path="a"); r.file("edit_file", path="a", old_text="two", new_text="zwei ü 漢"); r.file("edit_file", path="a", old_text="absent", new_text="q")
for i in range(12): r.sh(f"echo {i}", "y" * 900)
got, did = r.compact(); rec = record(got)
ok("one\nzwei ü 漢\nthree\n" in rec, rec); ok("absent: old_text is not in a" in rec or "absent" in text(got), rec); r.end()
r = Run(window=6000)
open("a", "w").write("one\ntwo\nthree\n"); r.m.now = memory.manifest(r.dir)
r.file("edit_file", path="a", old_text="two", new_text="2")
for i in range(12): r.sh(f"echo {i}", "y" * 900)
got, did = r.compact(); ok(not did["files"], did["files"]); ok("It now reads:\n2" in text(got), "the receipt still shows the line it changed"); r.end()

# pages: a part is never taken for the whole
r = Run(window=6000)
open("a", "w").write("".join(f"row {i}\n" for i in range(300))); r.m.now = memory.manifest(r.dir)
r.file("read_file", path="a", limit=50); r.file("read_file", path="a", offset=50, limit=50)
got, did = r.compact(); ok(not r.m.texts, "a page is no file"); ok("truncated, next_offset 50" in text(got), "the mark stays"); r.end()

# cat prints a whole file: known without reading the command; a file that is written is known too
r = Run(window=6000)
open("a", "w").write("alpha\nbeta\n"); r.m.now = memory.manifest(r.dir)
r.sh("some odd way to print it", "alpha\nbeta"); r.file("write_text", path="b", text="no newline")
for i in range(12): r.sh(f"echo {i}", "y" * 900)
got, did = r.compact(); ok([f[0].rsplit("/", 1)[1] for f in did["files"]] == ["a", "b"], did["files"]); ok("no newline\n[no newline at the end]" in record(got), record(got)); r.end()

# a file outside the folder
r = Run(window=6000); o = tempfile.NamedTemporaryFile("w", delete=False); o.write("far\naway\n"); o.close()
r.file("read_file", path=o.name); r.sh("true")
for i in range(12): r.sh(f"echo {i}", "y" * 900)
got, did = r.compact(); ok("far\naway\n" in record(got), record(got))
r.sh("x", do=lambda: open(o.name, "w").write("new")); got, did = r.compact(); ok("different now" in record(got) and not did["files"], record(got)); os.unlink(o.name); r.end()

# several calls at once, one still without its receipt: nothing of it leaves
r = Run(window=3000)
for i in range(6): r.sh(f"echo {i}", "y" * 400)
r.m.add({"role": "assistant", "content": "", "tool_calls": [{"id": x, "type": "function", "function": {"name": "bash", "arguments": '{"command": "two"}'}} for x in ("p", "q")]})
r.give("p", "bash", {"command": "two"}, "first\nExit status: 0")
for i in range(6): r.sh(f"echo b{i}", "y" * 100)
got, did = r.compact(); ok(any(m.get("tool_call_id") == "p" for m in got), "its receipt is there"); ok(any(c["id"] == "q" for m in got for c in m.get("tool_calls") or []), "the open call is there")
r.give("q", "bash", {"command": "two"}, "late\nExit status: 0"); got, did = r.compact(); check(got); ok(True, "a late receipt finds its call"); r.end()

# again and again, the same each time, from the same journal; the list and what the user said stay
r = Run(window=4000); before = None
for i in range(60):
    r.sh(f"make step{i}", f"made {i} " * 30, status=int(i % 7 == 3))
    if i == 20: r.m.add({"role": "user", "content": "And keep the colours."})
    if i % 6 == 5:
        a, d = r.compact([(True, "first"), (False, "second")]); b, e = r.compact([(True, "first"), (False, "second")])
        d.pop("seconds"); e.pop("seconds"); ok(a == b and d == e, "the same twice"); ok(d["tokens"] <= d["most"], d)
        ok(not d["gone"] or "[x] first\n[ ] second" in record(a), "the list"); ok(i < 20 or any(m.get("content") == "And keep the colours." for m in a), "what the user said later")
        ok([m for m in a if m["role"] == "assistant"][-1].get("reasoning_content"), "the last thoughts stay")
ok(len(r.m.journal) == 2 + 120 + 1, "the journal lost nothing"); ok(r.m.receipt(1).endswith("made 0 " * 30 + "\nExit status: 0"), "recall is exact"); ok(r.m.receipt(999) is None, "no such step"); r.end()

# one receipt larger than all
r = Run(window=3000); r.sh("big", "z" * 30000)
for i in range(5): r.sh("s", "ok")
got, did = r.compact(); ok(did["tokens"] < 3000, did); ok("30000 characters, not shown" in record(got), record(got)); r.end()
r = Run(window=3000, reserve=500)
for i in range(4): r.sh("big", "z" * 9000 + str(i))
try: r.compact(); ok(False, "it must not fit")
except Full as e: ok("what must stay" in str(e), e)
r.end()

# a call that was refused before it ran, and arguments that are not JSON
r = Run(window=3000); i = r.ask("nope", {"x": "1"}); r.m.add({"role": "tool", "tool_call_id": i, "content": "Not run: there is no tool nope\nExit status: 2"})
for j in range(8): r.sh(f"e {j}", "y" * 400)
got, did = r.compact(); ok("Not run: there is no tool nope" in text(got), record(got)); r.end()

# the order of messages is that of the journal
r = Run(window=3000)
for j in range(30): r.sh(f"e {j}", "y" * random.Random(j).randint(1, 400), status=int(j % 5 == 0))
got, did = r.compact(); at = [r.m.journal.index(m) for m in got if m["role"] == "tool"]; ok(at == sorted(at), at); r.end()
try: check([{"role": "tool", "tool_call_id": "a", "content": ""}]); ok(False, "orphan")
except Full: ok(True, "")
print(f"{n_ok} checks ok")
