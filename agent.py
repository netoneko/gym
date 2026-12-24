"""One sh tool. Inject post and shell callables for embedded use."""
import json

SYSTEM = """Operate Akuma Linux via one /bin/sh command at a time.
Return JSON {"command":"..."} only. Execute the task directly. Use an empty command when done.
Each command starts in the original directory. Never use sudo."""
SCHEMA = {"type":"object", "properties":{"command":{"type":"string"}},
          "required":["command"], "additionalProperties":False}


def local(body):
    import urllib.request
    req = urllib.request.Request("http://127.0.0.1:8099/v1/chat/completions",
                                 json.dumps(body).encode(), {"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=90) as response:
        return json.load(response)


def step(messages, post=local):
    result = post(dict(messages=messages, model="local", temperature=0, max_tokens=128,
                       chat_template_kwargs={"enable_thinking": False},
                       response_format={"type":"json_schema",
                                        "json_schema":{"name":"bash","schema":SCHEMA}}))
    choice = result["choices"][0]
    if choice["finish_reason"] != "stop":
        raise ValueError("incomplete response")
    answer = choice["message"]["content"]
    action = json.loads(answer)
    if set(action) != {"command"} or not isinstance(action["command"], str):
        raise ValueError("invalid action")
    messages.append(dict(role="assistant", content=answer))
    return action["command"], result.get("usage"), result.get("timings")


def start(task, hints=""):
    return [dict(role="system", content=SYSTEM + "\n" + hints), dict(role="user", content=task)]


def routed(task):
    hints = ""
    if any(word in task.lower() for word in ("box", "container", "image", "docker")):
        hints = open("examples.txt").read() + open("hints.txt").read()
    prompt = 'Translate the request to the shortest correct Unix shell command. Output JSON {"command":"..."} only. Example: list files -> {"command":"ls"}. After successful execution return {"command":""}.\n'
    messages = start(task)
    messages[0]["content"] = prompt + hints
    return messages


def run(task, shell, post=local, hints=""):
    messages = routed(task) if hints is None else start(task, hints)
    for _ in range(5):
        command, _, _ = step(messages, post)
        if not command.strip():
            return
        status, output = shell(command)
        messages.append(dict(role="user", content="exit %s\n%s" % (status, output[-800:])))
    raise RuntimeError("step limit")


def interactive(command):
    import subprocess
    print(repr(command))
    if input("Run in this environment? [y/N] ") != "y":
        raise SystemExit("declined")
    p = subprocess.run(["/bin/sh", "-c", command], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
    output = p.stdout.decode(errors="replace")
    print(repr(output[-800:]))
    return p.returncode, output




def sequence(tasks, shell, post=local):
    """Caller supplies ordered steps. Stop on failure or missing command."""
    previous = ""
    for task in tasks:
        messages = routed(task)
        if previous and "previous output" in task.lower():
            messages[-1]["content"] += "\nPrevious output:\n" + previous
        command, _, _ = step(messages, post)
        if not command.strip():
            raise ValueError("empty step")
        status, output = shell(command)
        if status:
            raise RuntimeError("command failed")
        previous = output[-500:]
    return previous


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2:
        sequence(sys.argv[1:], interactive)
    else:
        run(sys.argv[1], interactive, hints=None)
