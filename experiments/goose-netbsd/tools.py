"""Stdio MCP tools for the disposable Goose NetBSD benchmark box."""
import json
import os
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


def command_output(argv, seconds):
    with tempfile.TemporaryFile() as output:
        try:
            result = subprocess.run(
                argv, stdin=subprocess.DEVNULL, stdout=output,
                stderr=subprocess.STDOUT, timeout=seconds, check=False,
            )
            status = result.returncode
        except subprocess.TimeoutExpired:
            status = 124
        output.seek(0)
        content = output.read(5001)
    text = content[:5000].decode("utf-8", errors="replace")
    if len(content) > 5000:
        text += "\n[output truncated]"
    return {"content": [{"type": "text", "text": f"{text}\nExit status: {status}"}],
            "isError": status != 0}


def bash(command):
    result = command_output(["timeout", "-k", "2", "60", "/bin/bash", "-c", command], 65)
    if path := os.environ.get("GYM_BASH_LOG"):
        with open(path, "a") as log:
            print(json.dumps(result["content"][0]["text"].rsplit("\nExit status:", 1)[0]), file=log)
    return result


def webfetch(url):
    target = urlsplit(url)
    if target.scheme not in ("http", "https") or not target.hostname or target.username:
        raise ValueError("Expected an HTTP or HTTPS URL without credentials")
    return command_output(
        ["curl", "-qfsSL", "--proto", "=http,https", "--proto-redir", "=http,https",
         "--max-redirs", "5", "--max-time", "30", "--max-filesize", "1048576", "--", url],
        32,
    )


tasks = {}


def task_list():
    return {"content": [{"type": "text", "text": json.dumps(tasks)}]}


def task_set(id, description, status):
    if status not in ("pending", "in_progress", "done", "blocked"):
        raise ValueError("Invalid task status")
    tasks[id] = {"description": description, "status": status}
    return task_list()


def tool(name, description, properties, handler):
    return ({"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties, "required": list(properties),
        "additionalProperties": False,
    }}, handler)


string = {"type": "string"}
available = dict([("bash", tool("bash", "Run one Bash command in the benchmark box.",
                               {"command": string}, bash))])
if sys.argv[1] in ("webfetch", "tasks"):
    available["webfetch"] = tool("webfetch", "Fetch an HTTP or HTTPS URL and return its response text.",
                                 {"url": string}, webfetch)
if sys.argv[1] == "tasks":
    available["task_list"] = tool("task_list", "List the current session's tasks.", {}, task_list)
    available["task_set"] = tool("task_set", "Create or update a task in the current session.",
                                 {"id": string, "description": string,
                                  "status": {"type": "string", "enum": [
                                      "pending", "in_progress", "done", "blocked"]}}, task_set)

for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request:
        continue
    reply = {"jsonrpc": "2.0", "id": request["id"]}
    method = request["method"]
    if method == "initialize":
        reply["result"] = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                           "serverInfo": {"name": "gym-netbsd", "version": "1"}}
    elif method == "tools/list":
        reply["result"] = {"tools": [definition for definition, _ in available.values()]}
    elif method == "tools/call":
        try:
            params = request["params"]
            _, handler = available[params["name"]]
            reply["result"] = handler(**params.get("arguments", {}))
        except (KeyError, TypeError, ValueError, OSError) as error:
            reply["result"] = {"content": [{"type": "text", "text": str(error)}], "isError": True}
    elif method == "ping":
        reply["result"] = {}
    else:
        reply["error"] = {"code": -32601, "message": "Method not found"}
    print(json.dumps(reply), flush=True)
