import io
import json
import struct
import unittest
from unittest.mock import Mock

from analyze import features, load, permute, score, split
from build import example, finished, render
from capture import select, validate
from weights import q6


def turn():
    f = dict(name='write_text', arguments=json.dumps(dict(text='\\\\')))
    return dict(status=200, kind='turn',
                request=dict(tool_choice='auto', tools=[dict(type='function')],
                             messages=[dict(role='system', content='s'),
                                       dict(role='user', content='u')]),
                response=dict(usage=dict(prompt_tokens=10), choices=[
                    dict(finish_reason='tool_calls', message=dict(
                        content='', tool_calls=[dict(function=f)]))]))


class Tests(unittest.TestCase):
    def test_finished(self):
        p = Mock()
        p.open.return_value = io.BytesIO(b'{"exit":0,"reward":0}\n{}\n{"exit":')
        self.assertEqual(list(finished(p)), [dict(exit=0, reward=0)])

    def test_positions(self):
        t = turn()
        p = render(t['request'])
        self.assertTrue(p.startswith('[SYSTEM_PROMPT]s'))
        self.assertTrue(p.endswith('[INST]u[/INST]'))
        self.assertEqual(example('name', [t]), (p+'[TOOL_CALLS]', 1))
        self.assertEqual(example('args', [t]), (p+'[TOOL_CALLS]write_text[ARGS]', 1))
        u = turn()
        a = t['response']['choices'][0]['message']
        u['request']['messages'].extend([dict(a, role='assistant'), dict(role='tool', content='OK')])
        u['response']['choices'][0] = dict(finish_reason='stop', message=dict(content='secret'))
        s, label = example('decision', [t, u])
        self.assertEqual(label, 0)
        self.assertEqual(s, p+'[TOOL_CALLS]write_text[ARGS]'+json.dumps(dict(text='\\\\'))+
                         '</s>[TOOL_RESULTS]OK[/TOOL_RESULTS]')
        u['response']['choices'][0]['finish_reason'] = 'length'
        self.assertIsNone(example('decision', [t, u]))

    def test_groups(self):
        rows = [dict(task=str(i), label=i%2) for i in range(10)]
        with self.assertRaises(ValueError):
            split(rows+rows)
        a, b = split(select(rows+rows))
        self.assertFalse({r['task'] for r in a} & {r['task'] for r in b})
        self.assertEqual({r['label'] for r in b}, {0, 1})

    def test_control(self):
        labels = [0, 0, 1, 1]
        self.assertNotEqual(permute(labels), labels)
        self.assertEqual(sorted(permute(labels)), labels)

    def test_classifier(self):
        self.assertEqual(score([[0], [2]], [0, 1], [[0], [3]], [0, 1]), 1)
        self.assertEqual(score([[0], [2]], [1, 0], [[0], [3]], [0, 1]), 0)

    def test_hooks(self):
        with self.assertRaises(ValueError):
            validate([])
        with self.assertRaises(StopIteration):
            load(io.StringIO('{"count":1}\n'))
        heads = dict(features({'kqv_out-0': range(4096)}))
        self.assertEqual(heads['kqv_out-0/head31'][-1], 4095)

    def test_q6(self):
        block = bytes([0x21]*128+[0xe4]*64+[1]*16)+struct.pack('<e', 0.5)
        self.assertEqual(list(q6(block))[::32], [-15.5, -7.5, 1, 9]*2)
