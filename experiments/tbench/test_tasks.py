import unittest

import meow


class Api:
    def __init__(self, *replies): self.replies, self.seen, self._syntax = list(replies), [], ""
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


if __name__ == "__main__":
    unittest.main()
