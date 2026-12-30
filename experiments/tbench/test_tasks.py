import unittest

import meow


class Api:
    def __init__(self, *replies): self.replies, self.seen, self._syntax, self._messages = list(replies), [], "", []
    def message(self, m): self.seen.append(m); return self.replies.pop(0)
    def _log(self, *a): pass
    def observe(self, *a): pass
    def branch_start(self, *a): pass
    def agreed(self, *a): return False


def call(text):
    return {"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "tasks", "arguments": meow.json.dumps({"list": text})}}]}


STOP = {"role": "assistant", "content": "Here."}


def play(tools, *replies):
    api, q = Api(*replies), meow.Queue()
    m = meow.Meow(api=api, _in=q, out=meow.Queue(), tools=tools)
    q.put({"role": "user", "content": "go"})
    while not m.done():
        m.tick()
    return api


class TasksTests(unittest.TestCase):
    def test_list_forms(self):
        t = meow.TasksTool()
        self.assertEqual(t.run("[x] one\n[ ] two\n- [X] three\n2. [ ] four\n\n[] five\nsix"), "4 open of 6\nExit status: 0")
        self.assertEqual(t.open(), ["two", "four", "five", "six"])

    def test_asked_about_open_tasks_only(self):
        api = play([meow.TasksTool()], call("[x] one\n[ ] two"), STOP, call("[x] one\n[x] two"), STOP)
        self.assertIn("\n- two\n", api.seen[2]["content"])
        self.assertNotIn("- one", api.seen[2]["content"])
        self.assertEqual(api.replies, [])

    def test_gives_up_after_three(self):
        self.assertEqual(len(play([meow.TasksTool()], call("[ ] two"), *[STOP] * 9).seen), 5)

    def test_nothing_changes_without_the_tool_or_a_list(self):
        self.assertEqual(len(play([], STOP).seen), 1)
        self.assertEqual(len(play([meow.TasksTool()], STOP).seen), 1)

    def test_python_in_bash_is_sent_to_the_python_tool(self):
        for bad in ("curl -s x | python3 -c 'print(1)'", "python3 <<'E'\nprint(1)\nE", "python3 -u - << E\n1\nE", "cat > /tmp/a.py << 'E'\n1\nE\npython3 /tmp/a.py", "cat <<E > a.py\n1\nE", "python3 -c 'broken"):
            self.assertTrue(meow.PYTHON_SOURCE.search(bad), bad)
        for good in ("python3 a.py", "python3 -m venv x", "cat a.py", "cat > a.txt <<E\n1\nE", "apk add python3 && grep -c x y", "python3 a.py -c 3"):
            self.assertFalse(meow.PYTHON_SOURCE.search(good), good)
        bash = {"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "bash", "arguments": '{"command": "python3 -c \'print(6*7)\'"}'}}]}
        for on, tools, said in (("python", ["bash", "python"], "call the python tool"), ("python", ["bash"], "42"), ("", ["bash", "python"], "42")):
            meow.os.environ["MEOW_CATCH"] = on
            made = [{"bash": lambda: meow.BashTool(), "python": meow.PythonTool}[t]() for t in tools]
            self.assertIn(said, play(made, bash, STOP).seen[1]["content"])
        del meow.os.environ["MEOW_CATCH"]

    def test_a_list_is_asked_for_first(self):
        for on, tools, n in (("python+tasks", [meow.TasksTool()], 1), ("tasks", [], 0), ("", [meow.TasksTool()], 0)):
            meow.os.environ["MEOW_CATCH"] = on
            api = play(tools, call("[ ] two"), call("[x] two"), STOP) if tools else play(tools, STOP)
            self.assertEqual(sum(m["content"] == meow.START_LIST for m in api.seen), n)
            self.assertEqual(api._messages, [{"role": "user", "content": "go"}] * n)
        del meow.os.environ["MEOW_CATCH"]

    def test_the_list_survives_a_summary(self):
        t = meow.TasksTool()
        t.run("[x] one\n[ ] two")
        api = meow.API(tools=[t])
        api._post = lambda body, kind: {"content": "so far"}
        api._messages = [{"role": "user", "content": "go"}, {"role": "assistant", "content": "a"}, {"role": "tool", "content": "b"}, {"role": "assistant", "content": "c"}]
        api._summarize()
        self.assertTrue(api._messages[0]["content"].endswith("so far\n\nYour task list:\n[x] one\n[ ] two"))


if __name__ == "__main__":
    unittest.main()
