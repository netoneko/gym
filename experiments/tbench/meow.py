import time
import os
import sys
import time
import requests
import http.client
import re
import json
import _thread

class QueueEmpty(Exception):
    pass

class Queue:
    def __init__(self):
        self._q = []
        self._lock = _thread.allocate_lock() 

    def put(self, item):
        with self._lock:
            self._q.append(item)

    def __len__(self):
        with self._lock:
           return len(self._q)

    def get(self, **kwargs):
        return self.get_nowait()

    def get_nowait(self):
        with self._lock:
            if len(self._q) == 0:
                raise QueueEmpty()
            return self._q.pop(0)

class Tool:
    kind = None  # look or change, for a tool that runs no command; the others are judged by their command

    def __init__(self, name, params, required):
        self._name = name
        self._params = params
        self._required = required

    def name(self):
        return self._name

    def check(self, params):
        """Why these arguments cannot run, or None. Called with MEOW_TOOL_SYNTAX=check."""
        return None

    def to_json(self):
        about = {"description": self._about} if getattr(self, "_about", None) else {}
        return {
            "type": "function",
            "function": {
                "name": self._name,
                **about,
                "parameters": {
                    "type": "object",
                    "properties": self._params,
                    "required": self._required,
                },
            },
        }

class API:
    def __init__(self, **kwargs):
        self._token = kwargs.get("OPENAI_API_KEY")
        self._host = kwargs.get("OPENAI_HOST", "https://api.z.ai")
        self._model = kwargs.get("OPENAI_MODEL", "glm-5.3-flash")
        self._base_path = kwargs.get("OPENAI_BASE_PATH", "api/coding/paas/v4/chat/completions")
        self._messages = []
        self._tools = kwargs.get("tools", [])
        # One JSON line per round trip: request body, response, timing. Never the Authorization header.
        self._log_path = kwargs.get("MEOW_LOG")
        # Zero leaves termination to the task's wall-clock deadline.
        self._max_requests = int(kwargs.get("MEOW_MAX_REQUESTS") or 60)
        self._requests = 0
        # Compaction: when the last response's prompt + completion tokens reach this, summarize the earlier turns
        # before sending the next message (0 = never). The summary request keeps the tools and the history as its
        # prefix, so the server serves it from its prompt cache.
        self._compact_at = int(kwargs.get("MEOW_COMPACT_AT") or 0)
        self._compact_max_tokens = int(kwargs.get("MEOW_COMPACT_MAX_TOKENS") or 400)
        # summary (default): the model summarizes the earlier turns before the next request. bg: the same summary,
        # made in the background on a second server slot (below).
        # deterministic: memory.py makes the prompt from the journal again, by fixed rules and without the model. It needs
        # MEOW_CONTEXT, the server's window in tokens; its own trigger replaces MEOW_COMPACT_AT.
        self._compact_mode = kwargs.get("MEOW_COMPACT_MODE") or "summary"
        # MEOW_CONTEXT set, in any mode: a full window ends the session and says so, instead of being tried again.
        self._context = int(kwargs.get("MEOW_CONTEXT") or 0)
        self.memory = None
        if self._compact_mode == "deterministic":
            import memory
            self.memory = memory.Memory(self._context, **json.loads(kwargs.get("MEOW_MEMORY") or "{}"),
                                        recall=any(t.name() == "recall" for t in self._tools))
        # bg mode: two server slots (llama-server -np 2). The conversation lives on self._slot; when a reply with a
        # tool call reaches the trigger, a background thread summarizes on that slot (its cache holds the history)
        # and prefills the compacted base on the other slot while the tool runs. The next turn waits for it, then
        # goes to the other slot as base + that reply + the tool result.
        self._slot = 0
        self._bg = None  # (thread, result dict) while a background compaction is in flight
        self._instruction_text = None  # the user's instruction as first given, before any summary was attached
        self._last_total = 0
        self._compactions = 0
        # MEOW_BRANCH=1: while a slow command runs, write the replies to its two likely results, success on the
        # conversation's slot and failure on the other (llama-server -np 2). Only a result that is exactly the
        # guessed text takes a reply; no tool call from a branch runs before that.
        self._branch_on = (kwargs.get("MEOW_BRANCH") or "0") == "1"
        self._branches = None
        # MEOW_STOP_CHECKED=1: once a command has changed files and a later one has looked at the result
        # (docs/lifecycle.md), the next reply is the closing one: the model may not call a tool again.
        # =2: it may, but only a command that would change files again runs; one that would only look ends the task.
        self._stop_on = kwargs.get("MEOW_STOP_CHECKED") or "0"
        # MEOW_VERIFY=1: a model that wants to finish right after changing files has to run one more command first, once a task.
        self._verify = (kwargs.get("MEOW_VERIFY") or "0") == "1"
        # MEOW_THINK=any:256 or start:512,failed:512,any:64: at most so many thinking tokens a reply, by lifecycle state.
        self._think = {k: int(v) for k, v in (p.split(":") for p in (kwargs.get("MEOW_THINK") or "").split(",") if p)}
        # MEOW_AGREE=FILE: outputs another model got for this task, a JSON list. A command that prints one of them ends the task.
        try:
            self._agree = json.loads(read_text(kwargs["MEOW_AGREE"])) if kwargs.get("MEOW_AGREE") else []
        except ValueError:
            self._agree = []
        self._state, self._seen = "start", set()
        # MEOW_TOOL_SYNTAX=check: a script is parsed first, and one that does not parse is not run (docs/archive/tools-syntax.md)
        self._syntax = kwargs.get("MEOW_TOOL_SYNTAX") or ""

    def agreed(self, result, event):
        if not self._agree:
            return False
        import automaton
        output = automaton.plain(re.sub(r"\n?Exit status: -?\d+\s*$", "", result))
        if not output or output not in self._agree:
            return False
        self._messages.append(event)
        self._log({"messages": self._messages, "agreed": True}, time.time(), 200,
                  {"choices": [{"message": {"role": "assistant", "content": "Done."}}], "usage": {}})
        return True

    def observe(self, command, result, kind=None):
        """Moves the lifecycle state by one finished command. kind: what a tool that runs no command does, look or change."""
        if self._stop_on == "0" and not self._verify and not self._think:
            return
        import automaton
        m = re.search(r"\n?Exit status: (-?\d+)", result)
        output = (result[:m.start()] if m else result).strip()
        status = int(m.group(1)) if m else None
        ev = automaton.tool_event(kind, command, output, status, self._seen) if kind else automaton.event(command, output, status, self._seen)
        self._seen.add((command.strip(), output))
        self._state = automaton.step(self._state, ev)

    def _only_looks(self, message):
        import automaton
        calls = message.get("tool_calls") or []
        try:
            kinds = {t.name(): t.kind for t in self._tools}
            return bool(calls) and all((kinds.get(c["function"]["name"]) or automaton.event(json.loads(c["function"]["arguments"]).get("command", ""), "x", 0, ()))
                                       != "change" for c in calls)
        except Exception:
            return False

    def branch_start(self, command, output_so_far):
        """Called when a command starts. Commands that end within 50 ms cost nothing."""
        if not self._branch_on or self._bg:
            return
        self._branches = b = {"lock": _thread.allocate_lock(), "over": False, "list": []}
        body = {"model": self._model, "messages": list(self._messages),
                "tools": [t.to_json() for t in self._tools], "tool_choice": "auto"}
        call_id = self._messages[-1]["tool_calls"][0]["id"]
        slots = (self._slot, 1 - self._slot)

        def run():
            time.sleep(0.05)
            watched = watched_file(command)
            for i in range(2):
                if watched:  # as the file is now; then, on the other slot, as it is after its first change
                    guess = f"{read_text(watched).strip()}\nExit status: 0"
                    while i == 1 and guess == b["list"][0]["guess"]:
                        time.sleep(0.1)
                        if b["over"]:
                            return
                        guess = f"{read_text(watched).strip()}\nExit status: 0"
                else:
                    time.sleep(0.45 * i)
                    guess = guess_results(command, output_so_far())[i]
                if watched and i == 1:
                    self._branch_stop(b["list"][0])  # the file has changed: its guess is wrong, free the GPU
                br = {"guess": guess, "slot": slots[i], "t_start": time.time(), "finished": _thread.allocate_lock()}
                br["body"] = {**body, "id_slot": slots[i], "messages": body["messages"] + [
                    {"role": "tool", "tool_call_id": call_id, "content": guess}]}
                br["finished"].acquire()
                with b["lock"]:
                    if b["over"]:
                        return
                    b["list"].append(br)
                    br["conn"] = connect(self._host)
                _thread.start_new_thread(self._branch_run, (br,))
                if watched and i == 0:
                    # the other slot reads the conversation now, so that a change late in the wait finds it ready
                    try:
                        self._post({**br["body"], "id_slot": slots[1], "max_tokens": 0}, "branch-prefill")
                    except Exception:
                        pass

        _thread.start_new_thread(run, ())

    def _branch_run(self, br):
        try:
            c = br["conn"]
            c.request("POST", "/" + self._base_path, json.dumps(br["body"]),
                      {"Content-Type": "application/json", "Authorization": f"Bearer {self._token}"})
            r = c.getresponse()
            br["status"], br["response"] = r.status, json.loads(r.read())
        except Exception as e:
            br["error"] = repr(e)
        finally:
            br["t_end"] = time.time()
            br["finished"].release()

    @staticmethod
    def _branch_stop(br):
        try:
            br["conn"].sock.shutdown(2)  # the server stops writing when the client is gone
        except Exception:
            pass

    def _branch_take(self, content):
        """The branch that guessed this result, once its reply is complete; the others are stopped."""
        b, self._branches = self._branches, None
        if not b:
            return None
        t0 = time.time()
        with b["lock"]:
            b["over"] = True
        hit = next((br for br in b["list"] if br["guess"] == content), None)
        for br in b["list"]:
            if br is not hit:
                self._branch_stop(br)
                br["finished"].acquire()
                self._log({"guess": br["guess"], "slot": br["slot"], "started": br["t_start"]}, t0, br.get("status", 0),
                          {"usage": (br.get("response") or {}).get("usage")}, "branch-dropped")
        if not hit:
            return None
        hit["finished"].acquire()
        data = hit.get("response") or {}
        if hit.get("status") != 200 or not data.get("choices"):
            return None  # the ordinary request follows
        self._slot = hit["slot"]
        # t_start is when the result came: the time before it was the command's
        self._log(hit["body"], t0, 200, data, "turn", {"branch": {
            "started": hit["t_start"], "ended": hit["t_end"], "ahead_s": max(0, min(t0, hit["t_end"]) - hit["t_start"])}})
        usage = data.get("usage") or {}
        self._last_total = usage.get("prompt_tokens", 0) + usage.get("completion_tokens", 0)
        return data["choices"][0]["message"]

    def _log(self, body, t0, status, response, kind="turn", extra=None):
        if not self._log_path:
            return
        t1 = time.time()
        record = {"seq": self._requests, "kind": kind, "t_start": t0, "t_end": t1, "latency_s": t1 - t0,
                  "url": f"{self._host}/{self._base_path}", "status": status,
                  "request": body, "response": response, **(extra or {})}
        with open(self._log_path, "a") as f:
            f.write(json.dumps(record) + "\n")

    def _post(self, body, kind):
        t0 = time.time()
        res = requests.post(url=f"{self._host}/{self._base_path}", headers={
                                "Authorization": f"Bearer {self._token}",
                            }, json=body)
        try:
            data = res.json()
            self._log(body, t0, res.status_code, data, kind)
            err = data.get('error')
            if err and self._context and isinstance(err, dict) and err.get("type") == "exceed_context_size_error":
                raise RequestCap(f"the context is full: {err.get('n_prompt_tokens')} tokens, the window has {err.get('n_ctx')}")
            if err:
                raise Exception(err)
            usage = data.get("usage") or {}
            if kind == "turn":
                self._last_total = usage.get("prompt_tokens", 0) + usage.get("completion_tokens", 0)
            return data["choices"][0]["message"]
        finally:
            res.close()

    def _summarize(self):
        """Replace the turns between the instruction and the last assistant message with a summary."""
        msgs = self._messages
        first_user = next((i for i, m in enumerate(msgs) if m.get("role") == "user"), None)
        last_asst = max((i for i, m in enumerate(msgs) if m.get("role") == "assistant"), default=None)
        if first_user is None or last_asst is None or last_asst <= first_user + 1:
            return  # nothing between the instruction and the last turn to summarize
        # The history up to the last assistant message ends with tool results, so it is a valid conversation;
        # same tools, so the prefix is a cache hit.
        body = {
            "model": self._model,
            "messages": msgs[:last_asst] + [{"role": "user", "content": (
                "Pause the task. Summarize the progress so far for yourself, to continue from: the commands run "
                "and the key facts their output showed, what is established, and what remains to do. Be brief; "
                "plain text, no tool calls.")}],
            "tools": [t.to_json() for t in self._tools],
            "tool_choice": "none",
            # a thinking model spends the whole budget reasoning and leaves content empty: ask for the answer only
            "chat_template_kwargs": {"enable_thinking": False},
            "max_tokens": self._compact_max_tokens,
        }
        summary = self._summary_text(self._post(body, "compact"))
        instruction = dict(msgs[first_user])
        instruction["content"] = f"{instruction['content']}\n\nProgress so far (summary of earlier steps):\n{summary}"
        items = next((t.items for t in self._tools if t.name() == "tasks"), [])
        if items:  # the list was in the turns that are gone
            instruction["content"] += "\n\nYour task list:\n" + "\n".join(f"[{'x' if done else ' '}] {text}" for done, text in items)
        last = {k: v for k, v in msgs[last_asst].items() if k != "reasoning_content"}
        self._messages = msgs[:first_user] + [instruction, last] + msgs[last_asst + 1:]
        self._compactions += 1

    def _summary_request(self, history, slot):
        body = {
            "model": self._model,
            "messages": history + [{"role": "user", "content": (
                "Pause the task. Summarize the progress so far for yourself, to continue from: the commands run "
                "and the key facts their output showed, what is established, and what remains to do. Be brief; "
                "plain text, no tool calls.")}],
            "tools": [t.to_json() for t in self._tools],
            "tool_choice": "none",
            # a thinking model spends the whole budget reasoning and leaves content empty: ask for the answer only
            "chat_template_kwargs": {"enable_thinking": False},
            "max_tokens": self._compact_max_tokens,
        }
        if slot is not None:
            body["id_slot"] = slot
        return self._summary_text(self._post(body, "compact-summary"))

    @staticmethod
    def _summary_text(msg):
        """The summary's content, or its reasoning when the content is empty (cut off while still thinking)."""
        return (msg.get("content") or "").strip() or (msg.get("reasoning_content") or "").strip()

    def _bg_start(self):
        """Start the background compaction for the reply just received (the last message)."""
        msgs = list(self._messages)
        first_user = next((i for i, m in enumerate(msgs) if m.get("role") == "user"), None)
        if first_user is None or len(msgs) - 1 <= first_user + 1:
            return
        spare = 1 - self._slot
        result = {}
        if self._instruction_text is None:
            self._instruction_text = msgs[first_user].get("content") or ""
        instruction_text = self._instruction_text

        def work():
            try:
                t0 = time.time()
                summary = self._summary_request(msgs[:-1], self._slot)
                instruction = dict(msgs[first_user])
                instruction["content"] = f"{instruction_text}\n\nProgress so far (summary of earlier steps):\n{summary}"
                base = msgs[:first_user] + [instruction]
                t1 = time.time()
                self._post({"model": self._model, "messages": base, "tools": [t.to_json() for t in self._tools],
                            "tool_choice": "auto", "max_tokens": 0, "id_slot": spare}, "compact-prefill")
                result.update(base=base, spare=spare, summary_s=t1 - t0, prefill_s=time.time() - t1)
            except Exception as e:
                result["error"] = repr(e)

        th = _thread.allocate_lock()
        th.acquire()

        def run():
            try:
                work()
            finally:
                th.release()

        _thread.start_new_thread(run, ())
        self._bg = (th, result)

    def _bg_finish(self):
        """Wait for the background compaction and switch the conversation to the prepared slot."""
        th, result = self._bg
        self._bg = None
        t0 = time.time()
        th.acquire()
        wait_s = time.time() - t0
        self._log({"compact": "bg", "wait_s": wait_s, **{k: v for k, v in result.items() if k != "base"}},
                  t0, 0, {}, "compact-switch")
        if "base" not in result:
            return  # failed: keep going on the current slot
        reply = self._messages[-1]
        self._messages = result["base"] + [reply]
        self._slot = result["spare"]
        self._compactions += 1

    def _ask(self, path, body):
        res = requests.post(url=f"{self._host}/{path}", headers={"Authorization": f"Bearer {self._token}"}, json=body)
        try:
            return res.json()
        finally:
            res.close()

    def count(self, messages):
        """Exactly what the server will read for these messages and the tools: its own template, its own tokenizer."""
        prompt = self._ask("apply-template", {"messages": messages, "tools": [t.to_json() for t in self._tools], "tool_choice": "auto"})["prompt"]
        return len(self._ask("tokenize", {"content": prompt, "add_special": True, "parse_special": True})["tokens"])

    def _remember(self, items):
        """Adds the messages. Counts only if the prompt could be too long by now: a text has no more tokens than bytes."""
        import memory
        m = self.memory
        if not m.journal:
            m.journal.extend(self._messages)
        for item in items:
            m.add(item)
        if self._last_total and self._last_total + len(json.dumps(items, ensure_ascii=False).encode()) < m.trigger:
            self._messages += items
            return
        t0 = time.time()
        now = self.count(self._messages + items)
        if now < m.trigger:
            self._messages += items
            return
        try:
            self._messages, did = m.compact(self.count, next((t.items for t in self._tools if t.name() == "tasks"), []))
        except memory.Full as e:
            raise RequestCap(f"the context is full: {e}")
        self._compactions += 1
        self._log(dict(did, prompt_tokens=now), t0, 0, {}, "memory")

    def saw(self, call_id, name, args, result):
        t0 = time.time()
        try:
            did = self.memory.saw(call_id, name, args, result)
        except Exception as e:      # not the tool's fault: without this the model would be told that its tool failed
            raise RequestCap(f"infrastructure failure, the memory: {e!r}")
        self._log(dict(did, call=call_id, tool=name), t0, 0, {}, "memory-saw")

    def message(self, data, before=()):
        """One request. before: the other results of the same turn, which come ahead of data."""
        items = [*before, data]
        if self.memory:
            self._remember(items)
        elif self._compact_mode == "bg":
            if self._bg:
                self._bg_finish()
        elif self._compact_at and self._last_total >= self._compact_at:
            self._summarize()
        if not self.memory:
            self._messages += items
        self._requests += 1
        if self._max_requests and self._requests > self._max_requests:
            raise RequestCap(f"request cap {self._max_requests} reached")
        body = {
            "model": self._model,
            "messages": self._messages,
            "tools": [t.to_json() for t in self._tools],
            "tool_choice": "none" if self._stop_on == "1" and self._state == "checked" else "auto",
        }
        limit = self._think.get(self._state, self._think.get("any"))
        if limit:
            body["reasoning_budget_tokens"] = limit
        if self._compact_mode == "bg" or self._branch_on:
            body["id_slot"] = self._slot
        try:
            last_message = self._branch_take(data.get("content")) or self._post(body, "turn")
            if self._verify and self._state == "changed" and not last_message.get("tool_calls"):
                self._verify = False
                last_message = self._post({**body, "tool_choice": "required"}, "turn")
        except Exception:
            for _ in items:  # the worker retries this turn (Meow.tick puts it back): send it once
                self._messages.pop()
                if self.memory:
                    self.memory.undo()
            raise
        if self._stop_on == "2" and self._state == "checked" and self._only_looks(last_message):
            last_message = {**last_message, "tool_calls": [], "content": last_message.get("content") or "Done."}
        self._messages.append(sendable(last_message))
        if self.memory:
            self.memory.add(self._messages[-1])
        if (self._compact_mode == "bg" and self._compact_at and self._last_total >= self._compact_at
                and last_message.get("tool_calls")):
            self._bg_start()
        return last_message


def sendable(message):
    """The reply as it goes back to the server. llama-server answers 500 to a history holding a tool call whose arguments
    are not JSON, on every retry, which ends the session; such a call goes back with empty arguments. The log keeps the original."""
    def ok(call):
        try:
            return isinstance(json.loads(call["function"].get("arguments") or "{}"), dict)
        except ValueError:
            return False
    if all(ok(c) for c in message.get("tool_calls") or []):
        return message
    return {**message, "tool_calls": [c if ok(c) else {**c, "function": {**c["function"], "arguments": "{}"}}
                                      for c in message["tool_calls"]]}


def decode_arguments(tool, text):
    """(arguments, None), or (None, what is wrong with them). The decoded text is passed on exactly as it is."""
    try:
        params = json.loads(text or "{}")
    except ValueError as e:
        return None, f"the arguments are not valid JSON ({e})"
    if not isinstance(params, dict):
        return None, "the arguments must be a JSON object"
    kinds = {"string": str, "integer": int}
    for name in tool._required:
        if name not in params:
            return None, f"the argument {name} is missing"
    for name, value in params.items():
        if name not in tool._params:
            return None, f"there is no argument {name}"
        kind = tool._params[name]["type"]
        if value is None and name not in tool._required:
            continue
        if not isinstance(value, kinds[kind]) or isinstance(value, bool):
            return None, f"the argument {name} must be of type {kind}"
        if kind == "string" and "\0" in value:
            return None, f"the argument {name} contains a NUL character"
    return params, None


def connect(host):
    scheme, _, rest = host.partition("://")
    return (http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection)(rest.rstrip("/"))


def read_text(path):
    try:
        with open(path, errors="replace") as f:
            return f.read()
    except Exception:
        return ""


def watched_file(command):
    """The file of `sleep N && cat FILE`, the usual way to look again later: it can be read before the sleep ends."""
    m = re.fullmatch(r"\s*(?:cd\s+([\w./-]+)\s*&&\s*)?sleep\s+[\d.]+\s*(?:&&|;)\s*cat\s+([\w./][\w./-]*)\s*", command)
    return os.path.join(m.group(1) or "", m.group(2)) if m else None


def guess_results(command, so_far):
    """What the command will have printed if it works, and if it does not: the text of its own `&& echo` and
    `|| echo` (or `then echo` and `else echo`), else the path a final `ls` names, else nothing, with exit status 0 and 1."""
    word = r"""\s*echo\s+(?:"([^"$`\\]*)"|'([^']*)'|([\w./-]+))\s*"""
    def said(op, end):
        m = re.search(re.escape(op) + word + end, command)
        return next((g for g in m.groups() if g is not None), None) if m else None
    good, bad = said("&&", r"(?:\|\||;|$)"), said("||", r"(?:;|$)")
    if good is None and bad is None:  # if ...; then echo A; else echo B; fi
        good, bad = said("then", r"(?:;|\n)"), said("else", r"(?:;|\n)")
    ls = re.search(r"(?:&&|;|\n)\s*ls\s+([\w./-]+)\s*$", command)
    if good is None and ls and not ls.group(1).startswith("-"):
        good = ls.group(1)
    def result(text, code):
        return f"{(so_far + (text or '')).strip()}\nExit status: {code}"
    return result(good, 0), result(bad, 0 if bad is not None else 1)


# python -c, or a here-document that python reads or that becomes a .py file
PYTHON_SOURCE = re.compile(r"\bpython[\d.]*(?:\s+-[a-zA-Z]+)*\s+(?:-[a-zA-Z]*c\b|(?:-\s*)?<<)|\.py\s*<<|<<[^\n]*>\s*\S+\.py\b")


START_LIST = "Start by building a list of tasks: call the tasks tool with every part of the request. Then do them one by one and mark each when it is done."


class Meow:
    def __init__(self, api=None, _in=None, out=None, tools=None):
        self._api = api
        self._ticks = 0
        self._in = _in
        self._out =out
        self._done = False
        self._tools = tools
        # MEOW_SYNTAX_RETRIES: corrected calls allowed after a rejected one, before the task ends
        self._retries = int(os.getenv("MEOW_SYNTAX_RETRIES") or 1)
        self._rejected = 0  # rejections in a row
        # MEOW_CATCH: rules joined with +, each used only if its tool is there. python: Python source inside a bash command
        # is not run; the model is sent to the python tool. tasks: a turn after the request asks for a task list first.
        self._catch = (os.getenv("MEOW_CATCH") or "").split("+")
        self._start_list = "tasks" in self._catch
        # MEOW_ASKS: with the tasks tool, how often in a row a model that stops with open tasks is asked to go on (0 = never)
        self._asks = int(os.getenv("MEOW_ASKS") or 3)
        self._asked = 0

    def done(self):
        return self._done
    
    def tick(self):
        self._ticks += 1

        try:
            prompt = self._in.get_nowait()
        except QueueEmpty as e:
            return False # ignoring empty
        # Every call of a turn has its result by now. They go back together: asked after the first one, the model goes on
        # without the others, and then each answer it gets belongs to an older call, until the end of the session.
        before = []
        while prompt.get("role") == "tool" and len(self._in):
            before.append(prompt)
            prompt = self._in.get_nowait()
        self._out.put(prompt)
        if self._start_list and prompt.get("role") == "user" and self.find_tool("tasks"):
            self._api._messages.append(prompt)
            prompt = {"role": "user", "content": START_LIST}
            self._out.put(prompt)
        self._start_list = False
        try:
            message = self._api.message(prompt, before) if before else self._api.message(prompt)
        except RequestCap:
            raise
        except Exception:
            # Put the turn back so the worker retries it: dropped, the session had nothing left to do
            # and idled until the caller's timeout (a log write that failed on a full disk did that).
            for item in [*before, prompt]:
                self._in.put(item)
            raise
        self._out.put(message)
        tool_calls = message.get("tool_calls", [])
        self.run_tools(tool_calls)
        return True

    def run_tools(self, tool_calls):
        if len(tool_calls) == 0:
            tasks = self.find_tool("tasks")
            left = tasks.open() if tasks else []
            if left and self._asked < self._asks:
                self._asked += 1
                self._in.put({"role": "user", "content": "You stopped, but this is still open on your task list:\n"
                              + "\n".join(f"- {t}" for t in left)
                              + "\nGo on with it. If it is done, mark it done and give the full answer. If it cannot be done, say why."})
                return
            self._done = True
        else:
            self._asked = 0

        for tool_call in tool_calls:
            if self.catch_python(tool_call) or self.reject(tool_call):
                continue
            event = None
            try:
#                print(tool_call)
                func = tool_call["function"]
                tool = self.find_tool(func["name"])
                if not tool:
                    raise Exception(f"tool {func.get("name")} not found")

                params = json.loads(func.get("arguments", "{}"))
                # this is a fake event for printing 
                self._out.put({
                                  "role": "tool",
                                  "content": f"executing {tool.name()} with arguments {params}"
                              })
                
                if len(tool_calls) == 1 and not tool.kind:
                    self._api.branch_start(params.get("command", ""), tool.output_so_far)
                t0 = time.time()
                result = tool.run(**params)
                if getattr(self._api, "memory", None):
                    self._api.saw(tool_call["id"], tool.name(), params, result)
                if getattr(tool, "added", None):
                    self._api._log({"original": func}, t0, 0, {"added": tool.added}, "tool-imports")
                self._api.observe(f"{tool.name()} {json.dumps(params)}" if tool.kind else params.get("command", ""), result, tool.kind)
                event = {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": result,
                }
                if len(tool_calls) == 1 and self._api.agreed(result, event):
                    self._done = True

            except RequestCap:
                raise
            except Exception as e:
                event = {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": f"tool failed: {e}",
                }
            finally:
                # print(event)
                self._in.put(event)
                # we are not putting it into self._out because it will be processed on the next tick

    def catch_python(self, tool_call):
        """Answers a bash call that carries Python source with a pointer to the python tool, instead of running it."""
        func = tool_call["function"]
        if "python" not in self._catch or func["name"] == "python" or not self.find_tool("python"):
            return False
        try:
            command = json.loads(func.get("arguments") or "{}").get("command")
        except (ValueError, AttributeError):
            return False
        if not isinstance(command, str) or not PYTHON_SOURCE.search(command):
            return False
        self._api._log({"original": func}, time.time(), 0, {"caught": "python"}, "tool-catch")
        self._in.put({"role": "tool", "tool_call_id": tool_call["id"],
                      "content": "Not run: call the python tool to execute Python. It takes the source as it is, without shell quotes.\nExit status: 2"})
        return True

    def reject(self, tool_call):
        """Answers a call that cannot run with what is wrong with it, instead of running it. True if it did."""
        func, t0 = tool_call["function"], time.time()
        tool = self.find_tool(func["name"])
        if not tool:
            kind, why = "name", f"there is no tool {func['name']}"
        else:
            params, why = decode_arguments(tool, func.get("arguments"))
            kind = "arguments"
            if not why and self._api._syntax == "check":
                kind, why = "syntax", tool.check(params)
        again = self._rejected > 0
        if not why:
            if again:
                self._api._log({"original": func}, t0, 0, {"corrected": True}, "tool-retry")
            self._rejected = 0
            return False
        self._rejected += 1
        last = self._rejected > self._retries
        self._api._log({"original": func}, t0, 0, {"rejected": kind, "why": why, "in_a_row": self._rejected, "end": last}, "tool-reject")
        self._in.put({"role": "tool", "tool_call_id": tool_call["id"],
                      "content": f"Not run: {why}\nSend one corrected call.\nExit status: 2"})
        if last:
            print("no valid call after a rejected one, ending the session")
            self._done = True
        return True

    def find_tool(self, name):
        for tool in self._tools:
            if name == tool.name():
                return tool

class BashTool(Tool):
    def __init__(self, name="bash", shell="/bin/bash"):
        self._name = name
        self._shell = shell
        # MEOW_TOOL_TIMEOUT: seconds a command may run (0 = no limit). What it started and left running dies with it.
        self._seconds = int(os.getenv("MEOW_TOOL_TIMEOUT") or 0)
        self._limit = ["timeout", "-k", "2", str(self._seconds)] if self._seconds else []
        self._params = {
                 "command": {
                    "type": "string",
                },
                "timeout": {
                    "type": "integer",
                },
            }
        self._required = ["command"]

    def output_so_far(self):
        try:
            with open(self._out_file, errors="replace") as f:
                return f.read()
        except Exception:
            return ""

    def argv(self, script):
        return [self._shell, "-c", script]

    def env(self):
        return {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": os.getenv("HOME", "/")}

    def check(self, params):
        """bash -n with the shell that will run the script."""
        return self.parse([self._shell, "-n", "-c", params["command"]], None)

    def parse(self, argv, text):
        import subprocess
        try:
            p = subprocess.run(argv, input=text, stdin=subprocess.DEVNULL if text is None else None, env=self.env(),
                               capture_output=True, timeout=10)
        except (OSError, subprocess.SubprocessError) as e:
            raise RequestCap(f"infrastructure failure, the syntax check could not run: {e}")
        return p.stderr.decode(errors="replace").strip()[:600] or "syntax error" if p.returncode else None

    def execute(self, script):
        """(output file, exit code): the script is one argument, no other shell reads it."""
        import subprocess
        self._out_file = out_file = f"/tmp/meow.py-{time.time_ns()}.out"
        with open(out_file, "wb") as f:
            code = subprocess.run(self._limit + self.argv(script), env=self.env(), stdout=f, stderr=subprocess.STDOUT).returncode
        return out_file, code if code >= 0 else 128 - code

    # timeout is ignored
    def run(self, command: str, timeout=None):
        # print(f"command={command} timeout={timeout}")
        out_file, exit_code = self.execute(command)

        output = ""
        try:
            with open(out_file, errors="replace") as f:  # binary output (a download) must not fail the tool
                output = f.read().strip()
        except Exception as e:
            return f"Failed to open file {out_file}: {e}"
        finally:
            os.remove(out_file)

        # MEOW_TOOL_MAX_CHARS: keep the head and tail of a long output, so one page dump cannot fill the context
        cap = int(os.getenv("MEOW_TOOL_MAX_CHARS") or 0)
        if cap and len(output) > cap:
            output = (f"{output[:cap // 2]}\n[... {len(output) - cap} of {len(output)} characters cut: "
                      f"use grep, sed -n or head/tail to read the part you need ...]\n{output[-cap // 2:]}")
        if self._seconds and exit_code in (124, 137):
            output = f"{output}\n[stopped: the command was still running after {self._seconds} seconds]".strip()
        return f"{output}\nExit status: {exit_code}"


class PythonTool(BashTool):
    """Every call is a fresh interpreter; the source is one argument."""
    def __init__(self):
        super().__init__("python", "/usr/bin/python3")
        self._about = "Runs Python source in a fresh interpreter and returns what it prints. No shell reads the source."
        self._params = {"code": {"type": "string"}}
        self._required = ["code"]

    def check(self, params):
        # a traceback from compile() ends with the line, the caret and the message; its first lines are about this program
        why = self.parse([self._shell, "-c", "import sys; compile(sys.stdin.buffer.read(), '<tool-call>', 'exec', dont_inherit=True)"],
                         params["code"].encode(errors="surrogatepass"))
        return why and why[why.find('File "<tool-call>"'):] if why and '"<tool-call>"' in why else why

    def run(self, code: str):
        # MEOW_PY_IMPORTS=1: missing standard-library imports are added before the code runs (pyimports.py)
        self.added = []
        if os.getenv("MEOW_PY_IMPORTS") == "1":
            import subprocess
            helper = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pyimports.py")
            p = subprocess.run([self._shell, helper], input=code.encode(errors="surrogatepass"), env=self.env(), capture_output=True, timeout=10)
            if p.returncode == 0:
                fixed = json.loads(p.stdout)
                self.added, code = fixed["added"], fixed["source"]
        return super().run(code)


class WriteTextTool(Tool):
    def __init__(self):
        self._name = "write_text"
        self._about = "Writes text to a file, exactly as given: no quoting, no escapes of its own."
        self._params = {"path": {"type": "string"}, "text": {"type": "string"}}
        self._required = ["path", "text"]

    def output_so_far(self):
        return ""

    def run(self, path: str, text: str):
        try:
            with open(path, "wb") as f:
                n = f.write(text.encode())
        except OSError as e:
            return f"{e}\nExit status: 1"
        return f"wrote {n} bytes to {path}\nExit status: 0"


class FileTool(Tool):
    """read_file or edit_file, from filetools.py."""
    def __init__(self, name):
        import filetools
        self._run = filetools.run
        self._name = name
        self._about, self._params, self._required, self.kind = filetools.SPEC[name]

    def output_so_far(self):
        return ""

    def run(self, **params):
        return self._run(self._name, params)


class TasksTool(Tool):
    """The model's own task list. It always sends the whole list, so there is nothing to merge."""
    def __init__(self):
        self._name = "tasks"
        self._about = ("Your task list. Send the whole list every time, one task a line: "
                       "start a line with [x] when that task is done and with [ ] when it is open.")
        self._params = {"list": {"type": "string"}}
        self._required = ["list"]
        self.items = []  # (done, text)

    def output_so_far(self):
        return ""

    def run(self, list: str):
        self.items = []
        for line in list.splitlines():
            m = re.match(r"\s*(?:[-*]\s+|\d+[.)]\s+)?(?:\[\s*([xX]?)\s*\])?\s*(.*)", line)
            if m.group(2).strip():
                self.items.append((bool(m.group(1)), m.group(2).strip()))
        return f"{len(self.open())} open of {len(self.items)}\nExit status: 0"

    def open(self):
        return [text for done, text in self.items if not done]


class RecallTool(Tool):
    """An output that deterministic compaction moved out (memory.py). It gives back what was seen then, not what is there now."""
    def __init__(self):
        self._name = "recall"
        self._about = "Shows again the full output of an earlier step that the record of earlier steps lists, as it was then. step is the number after #."
        self._params = {"step": {"type": "integer"}}
        self._required = ["step"]
        self.api = None

    def output_so_far(self):
        return ""

    def run(self, step: int):
        text = self.api.memory.receipt(step) if self.api and self.api.memory else None
        return f"{text}\nExit status: 0" if text else f"there is no step {step}\nExit status: 1"


class RequestCap(Exception):
    """MEOW_MAX_REQUESTS reached: the session ends (the worker loop would otherwise retry forever)."""


class ThreadingEvent():
    def __init__(self):
        self._is_set = False
        self._lock = _thread.allocate_lock()

    def set(self):
        with self._lock:
            self._is_set = True

    def is_set(self):
        with self._lock:
            return self._is_set

    def wait_ms(self, milliseconds):
        time.sleep(milliseconds / 1000)

def print_event(**event):
#    print(event)
    role = event.get('role')
    content = event.get('content')
    reasoning = event.get('reasoning')
    if reasoning:
        print(reasoning)
    if content:
        print(content)

def find_shell(shell_env, path_env, shell_options):
    for shell in shell_options:
        for d in path_env.split(":"):
            try:
                possible_shell_path = f"{d}/{shell}"
                if os.stat(possible_shell_path):
                    return (shell, possible_shell_path)
            except Exception as e:
                # file not found
                pass

    # would resolve to (sh, /bin/sh) on the most basic system
    return (shell_env.split("/")[-1], shell_env)


if __name__ == "__main__":
    shell_name, shell = find_shell(shell_env=os.getenv("SHELL", "/bin/sh"),
                                   path_env=os.getenv("PATH", "/usr/local/bin:/usr/bin:/bin"),
                                   shell_options=["bash", "zsh", "sh"])
    # MEOW_TOOLS: any of bash, python, write, read, edit, tasks and recall joined with +, e.g. bash+write; bash alone by default
    makers = {"bash": lambda: BashTool(name=shell_name, shell=shell), "python": PythonTool, "write": WriteTextTool,
              "read": lambda: FileTool("read_file"), "edit": lambda: FileTool("edit_file"), "tasks": TasksTool, "recall": RecallTool}
    tools = [makers[t]() for t in (os.getenv("MEOW_TOOLS") or "bash").split("+")]
    endpoint = {k: os.getenv(k) for k in ("OPENAI_HOST", "OPENAI_MODEL", "OPENAI_BASE_PATH") if os.getenv(k)}
    api = API(OPENAI_API_KEY=os.getenv("OPENAI_API_KEY"), MEOW_LOG=os.getenv("MEOW_LOG"),
              MEOW_MAX_REQUESTS=os.getenv("MEOW_MAX_REQUESTS"), MEOW_COMPACT_AT=os.getenv("MEOW_COMPACT_AT"),
              MEOW_COMPACT_MAX_TOKENS=os.getenv("MEOW_COMPACT_MAX_TOKENS"),
              MEOW_COMPACT_MODE=os.getenv("MEOW_COMPACT_MODE"), MEOW_BRANCH=os.getenv("MEOW_BRANCH"),
              MEOW_STOP_CHECKED=os.getenv("MEOW_STOP_CHECKED"),
              MEOW_VERIFY=os.getenv("MEOW_VERIFY"),
              MEOW_THINK=os.getenv("MEOW_THINK"),
              MEOW_AGREE=os.getenv("MEOW_AGREE"),
              MEOW_TOOL_SYNTAX=os.getenv("MEOW_TOOL_SYNTAX"),
              MEOW_CONTEXT=os.getenv("MEOW_CONTEXT"), MEOW_MEMORY=os.getenv("MEOW_MEMORY"),
              tools=tools, **endpoint)
    for t in tools:
        if t.name() == "recall":
            t.api = api
    # Optional system prompt, read from the file MEOW_SYSTEM names; none by default.
    system_path = os.getenv("MEOW_SYSTEM")
    if system_path:
        with open(system_path) as f:
            api._messages.append({"role": "system", "content": f.read().strip()})
    incoming = Queue()
    out = Queue()
    meow = Meow(api=api, _in=incoming, out=out, tools=tools)

    stop = ThreadingEvent()
    work_finished = _thread.allocate_lock()
    # MEOW_MAX_ERRORS: consecutive failed turns (server errors, a log that cannot be written) before
    # the session ends, waiting a second longer after each; a success resets the count.
    max_errors = int(os.getenv("MEOW_MAX_ERRORS") or 5)
    def work(ms: int):
        work_finished.acquire()
        errors = 0
        try:
            while not stop.is_set():
                try:
                    busy = meow.tick()
                    errors = 0
                    if not busy:
                        stop.wait_ms(ms)
                except RequestCap as e:
                    print(e)
                    stop.set()
                except Exception as e:
                    errors += 1
                    print(f"turn failed ({errors}/{max_errors}): {e}")
                    if errors >= max_errors:
                        print("too many failed turns, ending the session")
                        stop.set()
                    else:
                        stop.wait_ms(1000 * errors)
        finally:
            work_finished.release()

    
    _thread.start_new_thread(work, (20,))

    line = input().strip()
    incoming.put({
                     "role": "user",
                     "content": line,
                 })

    print("processing request...")
    while not stop.is_set():
#        print('draining')
        try:
            event = out.get()
            print_event(**event)
        except QueueEmpty as e:
            stop.wait_ms(20)
        except Exception as e:
            print(e)
        finally:
            if meow.done() and len(out) == 0:
                stop.set() 


    print("shutting down...")
    sys.exit(0)
