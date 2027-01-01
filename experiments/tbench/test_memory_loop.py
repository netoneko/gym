"""meow.py with MEOW_COMPACT_MODE=deterministic against a server that plays the model: the loop, the log, a full window."""
import json, os, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
W = 3000; seen = []; fail = [0]
def size(q): return len(json.dumps([q["messages"], q.get("tools")])) // 4
def n_th(): fail[0] += 1; return fail[0]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/apply-template": a = {"prompt": json.dumps([q["messages"], q.get("tools")])}
        elif self.path == "/tokenize": a = {"tokens": [0] * (len(q["content"]) // 4)}
        elif n_th() % 9 == 8: a = {"error": {"code": 500, "message": "made to fail"}}
        elif size(q) > W: a = {"error": {"code": 400, "type": "exceed_context_size_error", "n_prompt_tokens": size(q), "n_ctx": W}}
        else:
            seen.append(q["messages"]); n = len(seen)
            m = {"role": "assistant", "content": "All done."} if n > 40 else {"role": "assistant", "content": "", "reasoning_content": "hm " * 30, "tool_calls": [{"id": f"c{n}.{k}", "type": "function", "function": {"name": "bash", "arguments": json.dumps({"command": f"echo {n} >> f; printf '%0300d' {n}"})}} for k in range(1 + 2 * (n % 5 == 2))]}
            a = {"choices": [{"message": m, "finish_reason": "stop"}], "usage": {"prompt_tokens": size(q), "completion_tokens": len(json.dumps(m)) // 4}}
        b = json.dumps(a).encode(); self.send_response(400 if "error" in a else 200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
s = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
here = os.path.dirname(os.path.abspath(__file__))
def play(mode):
    seen.clear(); d = tempfile.mkdtemp(); log = d + "/../" + os.path.basename(d) + ".jsonl"
    p = subprocess.run([sys.executable, here + "/meow.py"], input="Count.\n", text=True, capture_output=True, cwd=d, timeout=50, env=dict(os.environ, OPENAI_API_KEY="x", OPENAI_HOST=f"http://127.0.0.1:{s.server_port}",
        OPENAI_BASE_PATH="v1/chat/completions", OPENAI_MODEL="m", MEOW_LOG=log, MEOW_TOOLS="bash+tasks", MEOW_CONTEXT=str(W), MEOW_COMPACT_MODE=mode, MEOW_MEMORY='{"reserve": 500}', MEOW_ASKS="0"))
    return p.stdout, [json.loads(l) for l in open(log)]
out, L = play("deterministic"); did = [r["request"] for r in L if r["kind"] == "memory"]
assert "All done." in out and len(did) >= 3, (out[-400:], len(did)); assert all(d["tokens"] <= 2500 for d in did) and len([r for r in L if r["kind"] == "memory-saw"]) == 40 + 2 * 8
# whatever the turn had, its results are all there when the model is asked again, and none comes later
for m in seen:
    calls = next((x["tool_calls"] for x in reversed(m) if x.get("tool_calls")), [])
    if calls: assert [x.get("tool_call_id") for x in m[-len(calls):]] == [c["id"] for c in calls], m[-4:]
assert "made to fail" in out
assert all(m[0]["content"].startswith("Count.") for m in seen) and not [r for r in L if r["kind"] == "compact"]
assert all(r["request"]["changed"][0][0].endswith("/f") for r in L if r["kind"] == "memory-saw")
out, L = play("summary"); assert "the context is full" in out and all("made to fail" in l for l in out.splitlines() if "turn failed" in l), out[-300:]
print(f"ok, {len(did)} compactions, {sum(d['seconds'] for d in did):.2f} s in all")
