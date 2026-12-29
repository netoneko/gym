import io
import json
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import numpy as np

from analyze import balanced, permutations, predictions, scan, split
from build import example, finished, render
from capture import WIDTHS, read_capture, select, validate, wait_for_memory
from causal import held_out, trials
from freeze import freeze
from verify import unpack_q6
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
        labels = np.array([0, 0, 1, 1, 0, 0, 1, 1])
        shuffles = permutations(labels, 40, ['a']*4 + ['b']*4)
        np.testing.assert_array_equal(shuffles[0], labels)
        np.testing.assert_array_equal(shuffles[:, :4].sum(axis=1), 2)
        np.testing.assert_array_equal(shuffles[:, 4:].sum(axis=1), 2)
        self.assertEqual(len(np.unique(shuffles, axis=0)), 36)
        sampled = permutations(labels, 9)
        self.assertEqual(len(sampled), 10)
        np.testing.assert_array_equal(sampled.sum(axis=1), 4)

    def test_classifier(self):
        xs = np.array([[0, 1], [1, 6], [2, 2], [3, 5], [4, 2], [5, 6]])
        labels = permutations(np.array([0, 1, 0, 1, 0, 1]), 20)
        pred = predictions(xs, labels)
        for truth, fitted in zip(labels, pred):
            for i, guess in enumerate(fitted):
                keep = np.arange(len(xs)) != i
                d0, d1 = [np.sum((xs[i]-xs[keep & (truth == y)].mean(axis=0))**2)
                          for y in (0, 1)]
                self.assertEqual(guess, d1 < d0)
        self.assertEqual(balanced(pred, labels)[0], 1)
        results = scan([{'hooks': {'a': x, 'b': [i%3]}} for i, x in enumerate(xs)],
                       labels, labels)
        for item in results.values():
            self.assertGreaterEqual(item['max_p'], item['p'])
            self.assertEqual(item['max_p'], item['conditional_max_p'])

    def test_hooks(self):
        with self.assertRaises(ValueError):
            validate([])
        lines = [json.dumps(dict(name=k, values=[0]*n)) for k, n in WIDTHS.items()]
        lines += [json.dumps(dict(name='probe_stats', values=[0]*5))]
        self.assertEqual(len(validate(lines)), 105)
        with self.assertRaises(ValueError):
            validate(lines+[lines[0]])
        with self.assertRaises(ValueError):
            list(read_capture(io.StringIO('{"count":1,"mode":"args"}\n{"mode":"name"}\n')))

    def test_freeze(self):
        with TemporaryDirectory(dir=Path.cwd()) as tmp, patch('freeze.run_names', return_value=['sample']):
            root = Path(tmp)
            run = root / 'source' / 'sample'
            task = run / 'system-bg12000-r0-t1'
            task.mkdir(parents=True)
            (run / 'rows.jsonl').write_text('{"task":"t1","exit":0,"reward":1}\n')
            (task / 'requests.jsonl').write_text('{"data":1}\n')
            frozen = root / 'frozen'
            freeze(root / 'source', frozen)
            (task / 'requests.jsonl').write_text('changed')
            self.assertEqual((frozen / 'sample' / task.name / 'requests.jsonl').read_text(),
                             '{"data":1}\n')
            self.assertEqual(len(json.loads((frozen / 'manifest.json').read_text())), 2)

    def test_signed_trials(self):
        train = [dict(label=y, hooks={'l_out-12': [y, 2*y, 1]}) for y in (0, 1)]
        names, deltas = trials(train)
        self.assertEqual(names[:3], ['zero', 'fit+', 'fit-'])
        np.testing.assert_array_equal(deltas[0], 0)
        np.testing.assert_array_equal(deltas[1::2], -deltas[2::2])
        np.testing.assert_allclose(np.linalg.norm(deltas[1:], axis=1),
                                   np.linalg.norm(deltas[1]), rtol=1e-6)
        test = [dict(task=str(i), label=y, stats={'tokens': n})
                for i, (y, n) in enumerate([(1, 10), (1, 14), (0, 20), (0, 12)])]
        self.assertEqual([row['task'] for row in held_out(test)], ['0', '1', '3'])

    def test_memory_gate(self):
        with (patch('capture.subprocess.check_output', side_effect=[
                'Mem: 10000 5000 4000 0 1000 5119',
                'Mem: 10000 5000 4000 0 1000 5120',
        ]) as free, patch('capture.time.sleep') as sleep, patch('sys.stderr', new=io.StringIO())):
            self.assertEqual(wait_for_memory(), 5120)
            self.assertEqual(free.call_count, 2)
            sleep.assert_called_once_with(15)

    def test_q6(self):
        block = bytes([0x21]*128+[0xe4]*64+[1]*16)+struct.pack('<e', 0.5)
        self.assertEqual(list(q6(block))[::32], [-15.5, -7.5, 1, 9]*2)
        rng = np.random.default_rng(17)
        block = bytes(rng.integers(0, 256, 208, dtype=np.uint8)) + struct.pack('<e', 0.125)
        src = np.frombuffer(block, dtype=np.uint8)[None, :]
        np.testing.assert_array_equal(unpack_q6(src)[0], list(q6(block)))
