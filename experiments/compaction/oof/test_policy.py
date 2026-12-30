import json, os, unittest
import policy
def turn(i, command, output): return [dict(role='assistant', content='', reasoning_content='x', tool_calls=[dict(id=str(i), function=dict(name='bash', arguments=json.dumps(dict(command=command, timeout=9))))]), dict(role='tool', tool_call_id=str(i), content=output)]
def agent(kind, turns):
    class API:
        _compactions = 0
        def _log(self, *a): pass
    policy.install(API, kind); a = API(); a._messages = [dict(role='system', content='S'), dict(role='user', content='DO')] + sum(turns, []); a._summarize(); return a
class T(unittest.TestCase):
    def setUp(self): os.environ['LIST_CHARS'] = '2500'
    def test_list(self):
        a = agent('list', [turn(1, 'ls', 'a\nb\nExit status: 0'), turn(2, 'make', 'start\nx\nerror: bad\nExit status: 2'), turn(3, 'ls', 'c\nExit status: 0'), turn(4, 'cat z', 'z\nExit status: 0')])
        self.assertEqual([m['role'] for m in a._messages], ['system', 'user', 'assistant', 'tool'])
        self.assertTrue(a._messages[1]['content'].startswith('DO\n\n')); self.assertEqual(a.lines, ['$ make -> 2: start | error: bad', '$ ls -> 0: c'])
        a._messages += turn(5, 'id', 'root\nExit status: 0'); a._summarize()
        self.assertEqual(a.lines[-1], '$ cat z -> 0: z'); self.assertEqual(a._messages[1]['content'].count('Commands run'), 1)
    def test_bound(self):
        os.environ['LIST_CHARS'] = '60'; a = agent('list', [turn(i, 'command number %d' % i, 'ok\nExit status: 0') for i in range(9)])
        self.assertLessEqual(sum(map(len, a.lines)), 60); self.assertIn('number 7', a.lines[-1])
    def test_forget(self):
        a = agent('forget', [turn(1, 'ls', 'a'), turn(2, 'id', 'b')]); self.assertEqual(a._messages[1]['content'], 'DO'); self.assertEqual(len(a._messages), 4)
unittest.main()
