"""python3 test_branch.py: what meow guesses, and what it does with right, wrong and broken branches (a fake server)."""
import json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import meow
g = meow.guess_results
assert g('echo "hello" > hello.txt && sleep 5 && test -f hello.txt && echo "File exists" || echo "File does not exist"', "") == ("File exists\nExit status: 0", "File does not exist\nExit status: 0")
assert g("sleep 5 && mv a b", "") == ("\nExit status: 0", "\nExit status: 1")
assert g("echo hello > h; sleep 5; ls h", "")[0] == "h\nExit status: 0"
assert g("sleep 5; ls -la", "")[0] == "\nExit status: 0"
assert g('sleep 5; if [ -f h ]; then echo "yes"; else echo "no"; fi', "") == ("yes\nExit status: 0", "no\nExit status: 0")
assert g("make", "cc a.c\n") == ("cc a.c\nExit status: 0", "cc a.c\nExit status: 1")
assert g('x && echo "$HOME"', "")[0] == "\nExit status: 0"      # not a fixed text
seen, mode = [], {"bad": False}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); seen.append((time.time(), b))
        last = b["messages"][-1]; time.sleep(.2)
        if mode["bad"] and "id_slot" in b and len(seen) == 2: self.send_response(500); self.end_headers(); return
        m = {"role": "assistant", "content": "re:" + last["content"]}
        if last["role"] == "user": m["tool_calls"] = [{"id": "c1", "type": "function", "function": {"name": "bash", "arguments": json.dumps({"command": last["content"]})}}]
        d = json.dumps({"choices": [{"message": m}], "usage": {}}).encode()
        try: self.send_response(200); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
        except OSError: pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
def session(cmd, bad=False, on="1"):
    seen.clear(); mode["bad"] = bad; tools = [meow.BashTool()]
    api = meow.API(OPENAI_HOST=f"http://127.0.0.1:{srv.server_port}", OPENAI_BASE_PATH="x", MEOW_BRANCH=on, tools=tools)
    q, o = meow.Queue(), meow.Queue(); m = meow.Meow(api=api, _in=q, out=o, tools=tools); q.put({"role": "user", "content": cmd})
    t = time.time(); m.tick(); t1 = time.time(); m.tick(); return api, len(seen), time.time() - t1
api, n, dt = session("sleep 1"); assert api._messages[-1]["content"] == "re:\nExit status: 0" and api._slot == 0 and n == 3 and dt < .1, (n, dt)
api, n, dt = session("sleep 1; false"); assert api._messages[-1]["content"] == "re:\nExit status: 1" and api._slot == 1 and n == 3 and dt < .1
api, n, dt = session("sleep 1; echo surprise"); assert api._messages[-1]["content"] == "re:surprise\nExit status: 0" and api._slot == 0 and n == 4 and dt > .19
assert [x["role"] for x in api._messages] == ["user", "assistant", "tool", "assistant"]
import os, tempfile
os.chdir(tempfile.mkdtemp()); w = meow.watched_file
assert w("sleep 5 && cat s.txt") == "s.txt" and w("cd /t && sleep 5; cat s") == "/t/s" and not w("sleep 5 && cat a | wc") and not w("sleep 5 && cat -n a") and not w("rm x; sleep 1 && cat a")
open("s", "w").write("running\n"); api, n, dt = session("sleep 1 && cat s"); assert api._messages[-1]["content"] == "re:running\nExit status: 0" and api._slot == 0 and n == 3 and dt < .1, n
threading.Timer(.4, lambda: open("s", "w").write("done\n")).start()
api, n, dt = session("sleep 1.2 && cat s"); assert api._messages[-1]["content"] == "re:done\nExit status: 0" and api._slot == 1 and n == 4 and dt < .1, (n, dt)
api, n, dt = session("true"); assert n == 2                         # a fast command starts no branch
api, n, dt = session("sleep 1", bad=True); assert api._messages[-1]["content"] == "re:\nExit status: 0" and n == 4   # the branch failed: asked again
api, n, dt = session("sleep 1", on="0"); assert n == 2
os.environ["MEOW_TOOL_TIMEOUT"] = "1"; b = meow.BashTool(); t = time.time()
assert b.run("echo a; while true; do sleep .2; done") == "a\n[stopped: the command was still running after 1 seconds]\nExit status: 124" and time.time() - t < 2
t = time.time(); assert b.run("(sleep 1.5; echo late > late) & echo b") == "b\nExit status: 0" and time.time() - t < .5
time.sleep(1.8); assert os.path.exists("late")      # a background job outlives a command that ended in time
del os.environ["MEOW_TOOL_TIMEOUT"]
print("ok")
