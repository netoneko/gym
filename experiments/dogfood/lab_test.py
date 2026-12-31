"""python3 lab_test.py: the wrapper with a Socrates of cardboard. Needs LAB_RAW (the recorded runs) and the sandbox, no model."""
import json, os, tempfile, unittest
from pathlib import Path
import lab as L
from cohort import replay
WRONG = "printf '%s\\n' 68 288 234 164 68 > pigeon.txt"; GOOD = "printf '%s\\n' 68 288 234 164 310 > pigeon.txt"; NAME = 'chain-9-plain-21'


class Cardboard:
    """Plays a list of commands for each (seed, forced?); None is a last answer."""
    def __init__(self, plays): self.plays, self.heard, self.forced, self.seed = plays, [], False, None
    def ask(self, line):
        self.heard.append(line); w = line.split()
        if w[0] in ('reset', 'seed'): self.n, self.calls, self.forced = 0, [], False
        if w[0] == 'seed': self.seed = int(w[1])
        if w[0] == 'count': return dict(tokens=len(w) - 1, can_be_forced=len(w) - 1 <= 8)
        if w[0] == 'force': self.forced = True
        if w[0] == 'answer': assert len(json.loads(line[7:])) == 1
        if w[0] != 'run': return {}
        c = self.plays[self.seed, self.forced][self.n]; self.n += 1
        if c is None: return dict(stopped='answer', action='reply', calls=self.calls, written='done', words=[1])
        self.calls = self.calls + [dict(op='bash', args=dict(command=c))]
        return dict(stopped='action', action='bash', calls=self.calls, written=c, words=[1])


class Test(unittest.TestCase):
    def lab(self, plays, out=None): self.out = out or Path(tempfile.mkdtemp()) / 't.jsonl'; self.s = Cardboard(plays); l = L.Lab(self.out, socrates=self.s, machine='cardboard'); self.addCleanup(l.close); return l
    def test_a_look_does_not_end_a_try(self):
        t, = self.lab({(1, False): ['cat cobalt.txt', GOOD]}).case(NAME).at(15, 48).explore([1])
        self.assertEqual((t['end'], t['right'], len(t['turns'])), ('wrote', True, 2)); self.assertIn('answer ["310\\n288\\n234\\n164\\n68\\nExit status: 0"]', self.s.heard)
    def test_a_wrong_write_ends_it_even_with_the_same_words(self):
        k = self.lab({(1, False): [WRONG], (2, False): ['cat cobalt.txt'] * 9, (3, False): [None], (4, False): ['echo 1 > cobalt.txt; ' + GOOD]}).case(NAME)
        self.assertEqual([(t['end'], t['right']) for t in k.at(15, 0).explore([1, 2, 3, 4])], [('wrote', False), ('only looked', False), ('answered', False), ('wrote', False)])
        b = L.Box(copy=k.box(15))
        try: k.judge.step(b, dict(command=WRONG)); self.assertTrue(k.judge.step(b, dict(command=WRONG))[2]); self.assertFalse(k.judge.step(b, dict(command='cat pigeon.txt'))[2])
        finally: b.close()
    def test_a_forced_try_has_a_twin_and_nothing_is_run_twice(self):
        plays = {(1, False): [WRONG], (1, True): [GOOD]}; l = self.lab(plays); t = l.case(NAME).at(15, 48).explore([1], force='so look at it')
        self.assertEqual(L.rates(t), dict(right=1, tries=1, twins_right=0, only_forced=1, only_twin=0)); self.assertEqual(len(self.out.read_text().splitlines()), 2)
        again = self.lab({}, self.out).case(NAME).at(15, 48).explore([1], force='so look at it'); self.assertEqual(again, t); self.assertEqual(self.s.heard, [])
    def test_groups_do_not_say_what_is_right(self):
        t = self.lab({(1, False): [GOOD], (2, False): [WRONG], (3, False): [WRONG]}).case(NAME).at(15, 48).explore([1, 2, 3]); g = L.groups(t)
        self.assertTrue(g.startswith('  2  wrote')); self.assertNotIn('right', g.lower()); self.assertNotIn('true', g.lower())
    def test_places_where_doing_nothing_passes_are_refused(self):
        k = self.lab({}).case('chain-1-look-21')
        with self.assertRaisesRegex(ValueError, 'nothing'): k.at(9, 0)
        k.at(8, 0)
    def test_what_may_be_forced(self):
        L.allowed(',\\slast\\nline')
        for x in ('cat it', 'a > b', '\\t'):
            with self.assertRaises(ValueError): L.allowed(x)
        with self.assertRaisesRegex(ValueError, '9 tokens'): self.lab({}).case(NAME).at(15, 48).explore([1], force='a b c d e f g h i')
    def test_a_sandbox_made_from_an_earlier_one_is_the_same(self):
        k = self.lab({}).case(NAME); k.box(12); near = k.box(15).snapshot(); b, _ = replay(k.r, 15)
        try: self.assertEqual(near, b.snapshot())
        finally: b.close()


if __name__ == '__main__': unittest.main()
