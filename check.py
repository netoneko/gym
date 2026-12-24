import json
import unittest
import agent


def replies(*commands):
    stream = iter(commands)

    def post(body):
        return {"choices":[{"finish_reason":"stop", "message":{
            "content":json.dumps({"command":next(stream)})}}]}
    return post


class Checks(unittest.TestCase):
    def test_stop(self):
        calls = []
        agent.run("test", lambda c: (0, "") if calls.append(c) is None else None,
                  replies("pwd", ""))
        self.assertEqual(calls, ["pwd"])

    def test_failed_step(self):
        with self.assertRaises(RuntimeError):
            agent.sequence(["a", "b"], lambda c: (1, ""), replies("false"))

    def test_type(self):
        with self.assertRaises(ValueError):
            agent.step([], replies(42))

    def test_limit(self):
        with self.assertRaises(RuntimeError):
            agent.run("loop", lambda c: (0, ""), replies(*["pwd"] * 5))


unittest.main()
