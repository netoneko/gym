"""python3 test_stop.py: MEOW_STOP_CHECKED takes the tools away exactly once a change has been looked at (a fake server)."""
import json, os, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import meow
asked, script, limits = [], [], []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); asked.append(b["tool_choice"]); limits.append(b.get("reasoning_budget_tokens")); m = {"role": "assistant", "content": "done"}
        if b["tool_choice"] != "none" and script: m["tool_calls"] = [{"id": f"c{len(asked)}", "type": "function", "function": {"name": "bash", "arguments": json.dumps({"command": script.pop(0)})}}]
        d = json.dumps({"choices": [{"message": m}], "usage": {}}).encode(); self.send_response(200); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
def session(*commands, on="1", verify="0", think="", agree=""):
    os.chdir(tempfile.mkdtemp()); asked.clear(); limits.clear(); script[:] = commands; tools = [meow.BashTool()]
    api = meow.API(OPENAI_HOST=f"http://127.0.0.1:{srv.server_port}", OPENAI_BASE_PATH="x", MEOW_STOP_CHECKED=on, MEOW_VERIFY=verify, MEOW_THINK=think, MEOW_AGREE=agree, tools=tools)
    q, o = meow.Queue(), meow.Queue(); m = meow.Meow(api=api, _in=q, out=o, tools=tools); q.put({"role": "user", "content": "go"})
    while not m.done(): m.tick()
    return asked[:]
assert session("echo a > f", "cat f", "ls", "ls -l") == ["auto", "auto", "none"]
assert session("echo a > f", "cat f", "ls", on="0") == ["auto"] * 4
assert session("echo a > f", "echo b > g", "ls") == ["auto", "auto", "auto", "none"]       # two changes, then the look
assert session("ls", "echo hi", "pwd") == ["auto"] * 4                                      # nothing was changed
assert session("echo a > f", "cat nofile", "cat f", "ls") == ["auto"] * 5                   # a failed look is not a check
# 2: another look ends it unrun, another change runs
assert session("echo a > f", "cat f", "touch ran", "ls ran", "ls", on="2") == ["auto"] * 5 and os.path.exists("ran") and script == []
assert session("echo a > f", "cat f", "ls -l", "touch ran", on="2") == ["auto"] * 3 and not os.path.exists("ran")
# verify: a finish right after a change is sent back once with a tool required; a finish after a look, or with no change, is not
class V(H):
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); asked.append(b["tool_choice"]); limits.append(b.get("reasoning_budget_tokens")); c = script.pop(0) if script else None
        if b["tool_choice"] == "required" and not c: c = "ls"
        m = {"role": "assistant", "content": "done"}
        if c: m["tool_calls"] = [{"id": f"c{len(asked)}", "type": "function", "function": {"name": "bash", "arguments": json.dumps({"command": c})}}]
        d = json.dumps({"choices": [{"message": m}], "usage": {}}).encode(); self.send_response(200); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
srv.RequestHandlerClass = V
assert session("echo a > f", on="0", verify="1") == ["auto", "auto", "required", "auto"]
assert session("echo a > f", "cat f", on="0", verify="1") == ["auto"] * 3
assert session("cat /etc/hosts", on="0", verify="1") == ["auto"] * 2
assert session("echo a > f", None, "echo b > f", on="0", verify="1") == ["auto", "auto", "required", "auto"]   # once a task
# thinking limits follow the state
session("echo a > f", "cat f", on="0", think="start:512,changed:32,any:64"); assert limits == [512, 32, 64], limits
session("ls", on="0"); assert limits == [None, None]
# another model's answer: the task ends when a command prints it, and never on an empty output
f = tempfile.mkstemp()[1]; json.dump(["a 1\nb"], open(f, "w"))
assert session("echo x", "printf './b\\na  1\\n'", "ls", on="0", agree=f) == ["auto"] * 2 and script == ["ls"]
json.dump([""], open(f, "w")); assert session("true", "echo x", on="0", agree=f) == ["auto"] * 3
assert session("echo x", on="0", agree="/none") == ["auto"] * 2
print("ok")
