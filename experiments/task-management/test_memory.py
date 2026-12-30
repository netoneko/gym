import json
import unittest

import memory
import sealed


def feed(arm, *receipts):
    m = memory.Memory(arm, 'Do it.')
    return m, [m.after(*r) for r in receipts]


class MemoryTests(unittest.TestCase):
    def test_sealed_set_is_frozen(self):
        rows = memory.tasks('sealed')
        self.assertEqual((len(rows), len({r['group'] for r in rows})), (48, 24))
        self.assertFalse({r['template'] for r in rows} & {r['template'] for r in memory.tasks('fit')})

    def test_note_needs_same_output_and_status(self):
        same, moved = ('./n', 'skipped', 0), ('./n', '4 left', 0)
        for arm in ('note', 'check+note'):
            self.assertEqual(feed(arm, same, moved, ('ls', 'skipped', 0), moved)[1], ['', '', '', memory.NOTE])
            self.assertEqual(feed(arm, same, ('./n', 'skipped', 1))[1], ['', ''])
        self.assertEqual(feed('stock', same, same)[1], ['', ''])

    def test_reminder_is_as_long_as_the_ledger(self):
        receipts = [('cat a.txt', 'x\ny', 0), ('./n', 'skipped', 0), ('./n', 'skipped', 0)]
        for a, b in zip(feed('ledger', *receipts)[1], feed('reminder', *receipts)[1]):
            self.assertLess(abs(len(a) - len(b)), 70)
        self.assertIn('./n | ran 2 times | exit 0 | skipped', feed('ledger', *receipts)[1][-1])

    def test_check_asks_once(self):
        m = memory.Memory('check', 'Do it.')
        self.assertEqual([m.stop(), m.stop()], [memory.CHECK, None])
        self.assertIsNone(memory.Memory('ledger', 'Do it.').stop())

    def test_ask_wants_a_tool_call_or_a_verdict(self):
        m = memory.Memory('ask3', 'Do it.')
        self.assertEqual([m.stop('Done, all good.'), m.stop('It is fine.'), m.stop('Yes.')], [memory.ASK.format(tasks='Do it')] * 3)
        self.assertEqual((m.stop('Well.'), m.gave_up), (None, True))
        for answer in ('DONE', '**Blocked:** no key'):
            m = memory.Memory('ask3', 'Do it.')
            m.stop('I will do it.')
            self.assertEqual((m.stop(answer), m.gave_up), (None, False))
        m = memory.Memory('ask1', 'Do it.')
        m.stop()
        m.after('ls', 'x', 0)
        self.assertEqual((m.stop('DONE'), m.stop('Hm.'), m.gave_up), (memory.ASK.format(tasks='Do it'), None, True))

    def test_ask_lists_the_parts_of_the_request(self):
        self.assertEqual(memory.parts('Two files: a.txt with x, and b.txt with y. Leave c.txt alone.'),
                         'Two files:\n1. a.txt with x\n2. b.txt with y\n3. Leave c.txt alone')
        self.assertEqual(memory.parts('Copy hazel.csv into grove.'), 'Copy hazel.csv into grove')
        self.assertIn('1. First.sh', memory.Memory('ask3', 'First.sh runs. Then stop.').stop())

    def test_facts_come_with_a_repeat_or_a_stop(self):
        m, added = feed('facts3', ('./n', 'skipped', 0), ('ls', 'a', 0), ('./n', 'skipped', 0), ('./n', '1 left', 0))
        self.assertEqual([bool(x) for x in added], [False, False, True, False])
        self.assertIn('./n | ran 3 times | exit 0 | 1 left', m.stop())
        self.assertIsNone(m.stop('DONE'))

    def test_catch_only_fruitless_calls_in_a_row(self):
        same, look = ('./n', 'skipped', 0), ('ls', 'a', 0)
        self.assertIsNone(feed('catch', same)[0].catch('./n'))
        m = feed('catch', same, same)[0]
        self.assertIn('2 times in a row, and the result was the same each time: skipped', m.catch('./n'))
        self.assertTrue(m.catch('./n'))
        self.assertIsNone(m.catch('ls'))
        self.assertEqual(m.caught, 2)
        for receipts in ((same, look, same), (('./n', '3 left', 0), ('./n', '2 left', 0), ('./n', '1 left', 0)), (same, ('./n', 'skipped', 1))):
            self.assertIsNone(feed('catch', *receipts)[0].catch('./n'))
        self.assertIsNone(feed('stock', same, same)[0].catch('./n'))

    def test_quote_is_another_plan(self):
        plan = 'The tray is full. I need to empty it first. Let me run ./n again.'
        self.assertEqual(memory.intent(plan, './n'), 'I need to empty it first.')
        self.assertIsNone(memory.intent('Still full. Let me try again.', './n'))
        self.assertIsNone(memory.intent('It is full. Let me try to empty it by', './n'))
        same = ('./n', 'skipped', 0)
        self.assertIn('You wrote: "I need to empty it first."', feed('catch+quote', same, same)[0].catch('./n', plan))
        self.assertNotIn('You wrote', feed('catch', same, same)[0].catch('./n', plan))

    def test_missing_file_is_known_from_the_text(self):
        gone = ('wc -l a.log', 'wc: a.log: No such file or directory', 1)
        for output in (gone[1], "cp: cannot stat 'a.log': No such file or directory", "awk: cannot open file `x/a.log' for reading: No such file or directory", 'mawk: cannot open "a.log" (No such file or directory)'):
            m, (text,) = feed('catch', ('c', output, 1))
            self.assertEqual(list(m.absent), ['a.log'], output)
            self.assertIn('say that it is missing', text)
        look = ('find . -type f', './pointer.txt\n./d/b.log', 0)
        m = feed('catch', gone, look, ('cat pointer.txt', 'a.log', 0), ('find . -name a.log', '', 0), ('wc -l < d/b.log > n', '', 0))[0]
        self.assertIn('a.log is missing', m.stop('Done.'))
        self.assertIsNone(m.stop('Done.'))
        self.assertIsNone(feed('catch', gone, look)[0].stop('a.log does not exist.'))
        for found in (('find . -type f', './d/a.log', 0), ('wc -l < d/a.log > n', '', 0)):
            self.assertIsNone(feed('catch', gone, found)[0].stop('Done.'))
        self.assertEqual(feed('catch', ('cp a b/', "cp: cannot create regular file 'b/': No such file or directory", 1))[1], [''])
        self.assertEqual(feed('stock', gone)[1], [''])


if __name__ == '__main__':
    unittest.main()
