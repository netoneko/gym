"""Deterministic compaction for meow.py (MEOW_COMPACT_MODE=deterministic, docs/deterministic-compaction.md). No model is asked.

The journal keeps every message as it came. The prompt is made from it again each time it grows too long: the request and what the
user said stay, the last exchanges stay, older ones leave in a fixed order and become lines of a record that is marked as the
harness's. A text counts as what a file holds now only if its hash is the file's: nothing is concluded from what a command looks like."""
import hashlib
import json
import os
import re
import time

VERSION = 1
RECENT = 4              # exchanges that stay as they are
ENTRIES = 5000          # the most files that are hashed after a call
BYTES = 32 * 1024 * 1024
SHORT = 240             # a receipt up to this length goes into the record whole
CLIP = 200              # of a command
HEAD = ("[Record of earlier steps, written by the harness and not by the user. Older steps were moved out of this conversation to save "
        "space. Outputs are copied, not summarized.]")


class Full(Exception):
    """What must stay does not fit."""


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8", "surrogatepass")).hexdigest()[:16]


def manifest(root, real=None):
    """{path: hash} of the regular files below root; None if there are too many to say. real: where root is on this side, if the tools run in a box."""
    found, size, n = {}, 0, 0
    top = real(root) if real else root
    for folder, folders, names in os.walk(top):
        folders.sort()
        for name in sorted(names):
            path = os.path.join(folder, name)
            shown = root + path[len(top):]
            try:
                st = os.lstat(path)
                if st.st_mode & 0o170000 != 0o100000:
                    found[shown] = f"not a file {st.st_mode:o}"
                    continue
                n += 1
                size += st.st_size
                if n > ENTRIES or size > BYTES:
                    return None
                with open(path, "rb") as f:
                    found[shown] = sha(f.read())
            except OSError as e:
                found[shown] = f"error {e.errno}"
    return found


def hash_of(path):
    try:
        if os.stat(path).st_mode & 0o170000 == 0o100000 and os.stat(path).st_size <= BYTES:
            with open(path, "rb") as f:
                return sha(f.read())
    except OSError:
        pass
    return None


def split(result):
    """(output, exit status or None) of a receipt."""
    m = re.search(r"\n?Exit status: (-?\d+)\s*$", result)
    return (result[:m.start()], int(m.group(1))) if m else (result, None)


def clip(text, most):
    text = text.strip()
    return text if len(text) <= most else f"{text[:most]} [... {len(text) - most} more characters]"


def describe(name, args):
    if name == "write_text":
        return f"write_text {args.get('path')} ({len(args.get('text') or '')} characters)"
    if name == "read_file":
        return f"read_file {args.get('path')}" + "".join(f" {k}={args[k]}" for k in ("offset", "limit") if args.get(k) is not None)
    if name == "edit_file":
        return f"edit_file {args.get('path')}: {clip(args.get('old_text') or '', 80)!r} -> {clip(args.get('new_text') or '', 80)!r}"
    return f"{name}: {clip(next((v for v in args.values() if isinstance(v, str)), ''), CLIP)}"


class Memory:
    def __init__(self, window, reserve=2048, trigger=0.75, target=0.5, recent=RECENT, root=None, recall=False, real=None):
        """Sizes in tokens, trigger and target as shares of the window."""
        self.window, self.reserve, self.recent, self.recall = window, reserve, recent, recall
        self.most = window - reserve                         # no prompt may be longer
        self.trigger = min(int(window * trigger), self.most)
        self.target = min(int(window * target), self.trigger)
        self.root = os.path.abspath(root or os.getcwd())
        self.journal = []       # every message
        self.calls = {}         # call id: what the harness knows of it
        self.real = real        # for a box: gives the path on this side for a path inside it
        self.now = manifest(self.root, real)
        self.outside = {}       # files elsewhere that a file tool named
        self.texts = {}         # (path, hash): (text, step) of a file that was seen or written whole
        self.compactions = 0

    # -- what happened -------------------------------------------------------------------------------------------------

    def saw(self, call_id, name, args, result):
        """After a tool ran. What it changed is found by looking, whatever the tool was."""
        t0 = time.time()
        before, self.now = self.now, manifest(self.root, self.real)
        unknown = before is None or self.now is None
        changed = [] if unknown else sorted(p for p in set(before) | set(self.now) if before.get(p) != self.now.get(p))
        output, status = split(result)
        path = args.get("path") if name in ("read_file", "write_text", "edit_file") else None
        path = os.path.normpath(os.path.join(self.root if self.real else os.getcwd(), path)) if isinstance(path, str) and path and "\0" not in path else None
        had = self.outside.get(path) or (before or {}).get(path)
        for p in list(self.outside) + ([path] if path else []):
            if unknown or p not in self.now:
                self.outside[p] = hash_of(self.real(p) if self.real else p)
        step = len(self.calls) + 1
        call = self.calls[call_id] = {"step": step, "name": name, "args": args, "status": status, "changed": changed, "unknown": unknown, "path": path,
                                      "version": self.version(path) if path else None, "state": None if unknown else sha(json.dumps(sorted(self.now.items())))}
        if status == 0:
            self._learn(call, output, had)
        return {"step": step, "state": call["state"], "changed": [[p, None if unknown else self.now.get(p)] for p in changed], "path": path,
                "version": call["version"], "unknown": unknown, "seconds": round(time.time() - t0, 4)}

    def version(self, path):
        if self.now is not None and path in self.now:
            return self.now[path]
        return self.outside.get(path)

    def _learn(self, call, output, had):
        """Keeps a text only if its hash is that of a file as it is now."""
        name, args, path = call["name"], call["args"], call["path"]
        def keep(p, text):
            v = self.version(p)
            if text and v and sha(text) == v:
                self.texts[(p, v)] = (text, call["step"])
                return True
        if name == "write_text":
            keep(path, args["text"])
        elif name == "edit_file":
            old = self.texts.get((path, had))
            if old and old[0].count(args["old_text"]) == 1:
                keep(path, old[0].replace(args["old_text"], args["new_text"]))
        elif name == "read_file":
            body = output[:output.rfind("[" + args["path"] + ":")]
            keep(path, body) or keep(path, body[:-1])
        elif name != "tasks" and output and self.now is not None:
            by = {}
            for p, v in self.now.items():
                by.setdefault(v, p)
            for text in (output, output + "\n"):     # the output of a command comes without the space around it
                if sha(text) in by:
                    keep(by[sha(text)], text)

    def add(self, message):
        self.journal.append(message)

    def undo(self):
        self.journal.pop()

    # -- the prompt ----------------------------------------------------------------------------------------------------

    def exchanges(self):
        """(head, groups). The head ends with the first user message. A group is an assistant message and what followed it; groups that
        share a call are one, so a receipt never leaves without its call."""
        first = next((i for i, m in enumerate(self.journal) if m.get("role") == "user"), None)
        if first is None:
            raise Full("there is no user message")
        groups = []
        for m in self.journal[first + 1:]:
            if m.get("role") == "assistant" or not groups:
                groups.append([m])
            elif m.get("role") == "tool":
                at = next((i for i in range(len(groups) - 1, -1, -1) for x in groups[i] for c in x.get("tool_calls") or [] if c["id"] == m.get("tool_call_id")), None)
                if at is None:
                    raise Full(f"a receipt without a call: {m.get('tool_call_id')}")
                groups[at:] = [[x for g in groups[at:] for x in g] + [m]]
            else:
                groups[-1].append(m)
        return self.journal[:first + 1], groups

    def _facts(self, groups):
        """What decides the order of leaving, for each group."""
        facts, last = [], {}
        for i, g in enumerate(groups):
            got = {m["tool_call_id"]: m for m in g if m.get("role") == "tool"}
            calls = []
            for m in g:
                for c in m.get("tool_calls") or []:
                    known = self.calls.get(c["id"])
                    if not known:       # it was refused before it ran
                        try:
                            args = json.loads(c["function"].get("arguments") or "{}")
                        except ValueError:
                            args = None
                        known = {"step": None, "name": c["function"]["name"], "args": args if isinstance(args, dict) else {}, "status": 2, "state": None, "path": None, "version": None, "changed": []}
                    text = (got.get(c["id"]) or {}).get("content")
                    calls.append(dict(known, id=c["id"], text=text))
            f = {"calls": calls, "pending": any(c["text"] is None for c in calls), "said": [m["content"] for m in g if m.get("role") == "user"], "same_as": None}
            # the same calls with the same receipts and the same files: only the last one stays
            key = json.dumps([[c["name"], c["args"], c["text"], c["state"]] for c in calls], sort_keys=True) if calls and all(c["state"] for c in calls) else None
            if key:
                if key in last:
                    facts[last[key]]["same_as"] = i
                last[key] = i
            facts.append(f)
        return facts

    def _rank(self, f):
        """Lower leaves first."""
        calls = f["calls"]
        if f["same_as"] is not None:
            return 0
        if not calls or all(c["name"] == "tasks" for c in calls):    # the list itself is always shown
            return 1
        def one(c):
            output, status = split(c["text"] or "")
            if c["path"] and status == 0:
                if c["version"] != self.version(c["path"]):
                    return 1                                        # about a file that is different now
                return 2 if (c["path"], c["version"]) in self.texts else 5   # its text is in the record, or this is all there is
            if status not in (0, None):
                return 4
            return 2 if not output.strip() else 3
        return max(one(c) for c in calls)

    def _record(self, facts, gone, tasks, files, lines_from):
        """The text after the request."""
        out, skipped, count = [], 0, {}
        for i in sorted(gone):
            j = i
            while facts[j]["same_as"] is not None:
                j = facts[j]["same_as"]
            count.setdefault(j, []).append(i)
        for j, members in sorted(count.items()):
            f = facts[j]
            for c in f["calls"]:
                if c["name"] == "tasks":
                    continue
                if j < lines_from:
                    skipped += 1
                    continue
                output, status = split(c["text"] or "")
                steps = [x["step"] for i in members for x in facts[i]["calls"] if x["name"] == c["name"] and x["args"] == c["args"]]
                line = f"#{c['step'] or '-'} {describe(c['name'], c['args'])}\n   exit {status}"
                if len(members) + (j not in gone) > 1:
                    line += f", {len(members) + (j not in gone)} times with the same output and the same files, first at #{min(s for s in steps if s)}"
                if c["changed"]:
                    line += ", changed " + clip(", ".join(os.path.relpath(p, self.root) for p in c["changed"]), CLIP)
                body = output.strip()
                if c["path"] and status == 0 and c["version"] != self.version(c["path"]):
                    line += "; the file is different now"
                elif j not in gone:
                    line += "; its output is further down"
                elif not body:
                    line += ", no output"
                elif len(body) <= SHORT:
                    line += ":\n" + body
                else:
                    line += f", {len(body)} characters" + (f", recall {c['step']} shows them" if self.recall and c["step"] else ", not shown") + f"; it begins:\n{body[:SHORT // 2]}"
                out.append(line)
        text = HEAD
        if skipped:
            text += f"\n\n{skipped} older calls are not listed."
        if out:
            text += "\n\n" + "\n".join(out)
        if files:
            text += "\n\nFiles you have read or written whole, unchanged since:"
            for (path, _), (body, step) in files:
                text += f"\n--- {os.path.relpath(path, self.root)} (#{step}), {len(body)} characters\n{body}" + ("" if body.endswith("\n") else "\n[no newline at the end]\n") + "---"
        if tasks:
            text += "\n\nYour task list now:\n" + "\n".join(f"[{'x' if done else ' '}] {t}" for done, t in tasks)
        return text

    def compact(self, count, tasks=()):
        """(messages, what was done). count(messages) gives their exact length in tokens."""
        t0 = time.time()
        head, groups = self.exchanges()
        facts = self._facts(groups)
        for i, f in enumerate(facts):
            f["rank"] = self._rank(f)
        keep_from = max(0, len(groups) - self.recent)
        keep_from = min([keep_from] + [i for i, f in enumerate(facts) if f["pending"]])
        order = sorted((i for i in range(keep_from) if not facts[i]["said"]), key=lambda i: (facts[i]["rank"], i))
        gone, dropped, lines_from = set(), set(), 0

        def files():
            """Texts of files as they are now that no message shown holds."""
            shown = {c["step"] for i, f in enumerate(facts) if i not in gone for c in f["calls"]}
            return sorted(((k, v) for k, v in self.texts.items() if self.version(k[0]) == k[1] and v[1] not in shown and k not in dropped), key=lambda x: (x[1][1], x[0]))

        def render():
            out = [dict(m) for m in head]
            if gone:
                out[-1]["content"] = out[-1]["content"] + "\n\n" + self._record(facts, gone, tasks, files(), lines_from)
            for i, g in enumerate(groups):
                if i not in gone:
                    out += [m if i >= keep_from else {k: v for k, v in m.items() if k != "reasoning_content"} for m in g]
            return out

        before = count(self.journal)
        counted = 1
        messages = render()
        size = count(messages)
        while size > self.target:
            if order:       # as many as should be enough, then count again
                free = 0
                while order and free < (size - self.target) * 3:
                    i = order.pop(0)
                    gone.add(i)
                    free += max(0, sum(len(json.dumps(m, ensure_ascii=False)) for m in groups[i]) - SHORT - CLIP)
            elif size > self.trigger and files():
                dropped.add(max(files(), key=lambda x: (len(x[1][0]), x[0]))[0])
            elif size > self.trigger and lines_from < keep_from:
                lines_from = keep_from if keep_from - lines_from < 4 else (lines_from + keep_from) // 2
            else:
                break
            messages = render()
            size = count(messages)
            counted += 1
        if size > self.most:
            raise Full(f"what must stay has {size} tokens, {self.most} are allowed")
        check(messages, pending=True)
        self.compactions += 1
        steps = lambda idx: [c["step"] for i in sorted(idx) for c in facts[i]["calls"]]
        return messages, {"memory": VERSION, "window": self.window, "trigger": self.trigger, "target": self.target, "most": self.most, "recent": self.recent,
                          "journal_tokens": before, "tokens": size, "journal_messages": len(self.journal), "journal": sha(json.dumps(self.journal, sort_keys=True)),
                          "prompt": sha(json.dumps(messages, sort_keys=True)), "gone": [[c["step"], facts[i]["rank"], "same" if facts[i]["same_as"] is not None else "old"] for i in sorted(gone) for c in facts[i]["calls"]],
                          "kept": steps(i for i in range(len(groups)) if i not in gone), "recent_from": keep_from, "files": [[k[0], k[1], v[1]] for k, v in files()],
                          "files_left_out": [list(k) for k in sorted(dropped)], "lines_from": lines_from, "counted": counted, "seconds": round(time.time() - t0, 4)}

    def receipt(self, step):
        """What recall gives."""
        for m in self.journal:
            c = self.calls.get(m.get("tool_call_id")) if m.get("role") == "tool" else None
            if c and c["step"] == step:
                return f"#{step} {describe(c['name'], c['args'])}, as it was then:\n{m['content']}"
        return None


def check(messages, pending=False):
    """Every receipt has its call before it, once; and every call has its receipt, or is among the last ones."""
    open_, done = {}, set()
    for i, m in enumerate(messages):
        for c in m.get("tool_calls") or []:
            if c["id"] in open_ or c["id"] in done:
                raise Full(f"the call {c['id']} is there twice")
            open_[c["id"]] = i
        if m.get("role") == "tool":
            if open_.pop(m.get("tool_call_id"), None) is None:
                raise Full(f"a receipt without its call: {m.get('tool_call_id')}")
            done.add(m["tool_call_id"])
    if open_ and not pending:
        raise Full(f"calls without receipts: {sorted(open_)}")
