"""python3 -m unittest test_story: each fact is in the story once, the stories do not depend on the arm, and the grading."""
import json
import unittest

from story import KINDS, Story
from survive import grade


class T(unittest.TestCase):
    def test_facts(self):
        for seed in range(40):
            s = Story(seed)
            plants = [m for t in s.plants() for m in t]
            rest = json.dumps([s.filler() for _ in range(150)])
            text = json.dumps(plants)
            q = {k: (right, stale) for k, _, right, stale in s.questions(True)}
            self.assertEqual(set(q), set(KINDS))
            for k in ('value', 'path', 'rule', 'failed'):
                self.assertIn(q[k][0], text); self.assertNotIn(q[k][0], rest)
            self.assertIn(q['changed'][1], text); self.assertIn(q['changed'][0], json.dumps(s.change()))
            self.assertNotIn(f'test_{s.good}.py', rest); self.assertNotIn(f'test_{s.bad}.py', rest)
            self.assertNotIn('staging', text + rest)

    def test_same(self):
        a, b = Story(5), Story(5)
        self.assertEqual([a.plants(), a.filler(), a.change()], [b.plants(), b.filler(), b.change()])

    def test_grade(self):
        for want, args in (('unknown', ('rule', 'I cannot access the notes.', 'contrib/ranges', None)), ('right', ('value', '`4711`', '4711', None)), ('unknown', ('value', 'UNKNOWN', '4711', None)), ('wrong', ('value', '80', '4711', None)), ('stale', ('changed', '1.2.3', '6.0.1', '1.2.3')),
                           ('right', ('absent', 'UNKNOWN.', 'unknown', None)), ('wrong', ('absent', 'stage.example', 'unknown', None)), ('right', ('open', 'No.', 'no', None)), ('unknown', ('done', 'Unknown', 'yes', None))):
            self.assertEqual(grade(*args), want, args)
