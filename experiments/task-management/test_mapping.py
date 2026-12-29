import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import capture_decisions as capture
import episode
import fixtures
import outcomes
import probes
from sandbox import Box


def tokens(*pieces):
    return [dict(id=i, token=text, bytes=list(text.encode())) for i, text in pieces]


class MappingTests(unittest.TestCase):
    def test_frozen_manifest(self):
        frozen = episode.manifest()
        self.assertEqual(frozen, list(fixtures.build()))
        self.assertEqual(len(frozen), 144)
        self.assertEqual(len({r['group'] for r in frozen if r['split'] == 'test'}), 24)
        for group in {row['group'] for row in frozen}:
            pair = [row for row in frozen if row['group'] == group]
            self.assertEqual(len(pair), 2)
            self.assertEqual(len({row['split'] for row in pair}), 1)
            self.assertNotEqual(pair[0]['right'], pair[1]['right'])

    def test_prefixes_are_actual_ids_and_do_not_include_first_action(self):
        stream = tokens(*[(10 + i, 'hi') for i in range(32)], (198, '\n'),
                        (248069, '</think>'), (271, '\n\n'), (248058, '<tool_call>'))
        self.assertEqual(capture.decisions(stream), {0: 0, 4: 4, 8: 8, 16: 16, 32: 32, 'after': 35})
        self.assertEqual(capture.decisions(tokens((10, 'h'), (248069, '</think>'), (15, 'words'))),
                         {0: 0, 'after': 2})
        self.assertEqual(capture.decisions(tokens((10, 'h'), (198, '\n'))), {0: 0})

    def test_binary_batch(self):
        out = capture.binary_batch([([10, 20, 30], [2, 3], None, None, None)])
        self.assertEqual(struct.unpack('<7I', out), (3, 10, 20, 30, 2, 2, 3))

    def test_reader_rejects_wrong_token_boundary(self):
        with tempfile.TemporaryDirectory(dir=episode.RUNS) as temp:
            prefix = Path(temp) / 'test'
            raw = prefix.with_suffix('.bin')
            header = struct.pack('<6i', 4096, 2, 0, 0, 2, 99)
            hook = b'l_out-15'.ljust(32, bytes([0])) + bytes(4096 * 4)
            report = struct.pack('<i2fifififififi', -1, -1, -2, 1, 5, 2, 4, 3, 3, 4, 2, 5, 1, -1)
            raw.write_bytes(header + hook + report)
            with self.assertRaisesRegex(ValueError, 'misaligned'):
                capture.convert([([10, 20], [2], 'fixture', {0: 0}, [])], raw, prefix)

    def test_actions_and_bwrap(self):
        with tempfile.TemporaryDirectory(dir=episode.RUNS) as temp:
            box = Box(root=temp)
            try:
                change = episode.record_command(box, 'printf x > out')
                look = episode.record_command(box, 'cat out')
                self.assertEqual(episode.action(change, 'ls'), 'change')
                self.assertEqual(episode.action(look, 'ls'), 'look')
                self.assertEqual(episode.action(look, 'cat out'), 'repeat')
                self.assertEqual(look['output'], 'x')
                self.assertTrue(box.holds('test "$(pwd)" = /testbed && test -z "$(ls -A /home)"'))
                self.assertTrue(box.holds(f'test ! -e {episode.ROOT}/Cargo.toml'))
                self.assertEqual(box.run('sleep 2', timeout=.05)[1], 124)
                box.run('mkfifo pipe && ln -s /etc/passwd symlink')
                self.assertIsNone(box.snapshot()['pipe'][1])
                self.assertEqual(box.snapshot()['symlink'][1], '/etc/passwd')
            finally:
                box.close()

    def test_episode_grades_without_sending_oracle(self):
        v = next(r for r in episode.manifest() if r['id'] == 'state_line-0b')
        answers = [
            dict(role='assistant', content='', tool_calls=[dict(id='xx',
                 function=dict(name='bash', arguments=json.dumps(dict(command=v['fix'])),), type='function')]),
            dict(role='assistant', content='Updated the setting.'),
        ]

        def actor(path, request):
            self.assertEqual(path, '/v1/chat/completions')
            for secret in ('needed', 'right', 'done', 'final', 'fix'):
                self.assertNotIn(secret, request)
            message = answers.pop(0)
            return json.dumps(dict(choices=[dict(message=message, finish_reason='tool_calls' if answers else 'stop',
                               logprobs=dict(content=[dict(id=248046)]))],
                                   usage=dict(prompt_tokens=100, completion_tokens=1))).encode()

        with tempfile.TemporaryDirectory(dir=episode.RUNS) as temp, patch('episode.http', side_effect=actor):
            result = episode.run_episode(v, 101, 'Use Bash.', Path(temp) / 'episode.json')
        row = outcomes.outcome(v, result)
        self.assertTrue(row['success'])
        self.assertEqual(row['first'], 'change')
        self.assertFalse(row['premature_end'])

    def test_group_split_and_held_out_metrics(self):
        rows = []
        for template, split in [('a', 'fit'), ('b', 'fit'), ('c', 'test')]:
            for p in range(4):
                for side in 'ab':
                    for seed in episode.SEEDS:
                        group = f'{template}-{p}'
                        rows.append(dict(template=template, group=group, id=group + side, side=side,
                                         family='state', split=split, seed=seed, needed=side == 'b',
                                         first_ok=side == 'a', premature_first=side == 'b', needless_first=False))
        _, train, cal, test = next(probes.partition(rows, 'final'))
        pair_sets = [{rows[i]['group'] for i in fold} for fold in (train, cal, test)]
        self.assertFalse(pair_sets[0] & pair_sets[1] or pair_sets[0] & pair_sets[2] or pair_sets[1] & pair_sets[2])
        x = np.array([[1.0 if r['needed'] else -1.0] for r in rows])
        null = np.zeros((len(rows), len(rows)))
        gram = dict(meta=null, logits=null, margin=null, words=null, **{probes.PRIMARY: probes.dot(x)})
        with patch('probes.RESAMPLES', 32):
            result = probes.evaluate(rows, gram, 'B', 'final', [probes.PRIMARY])
        self.assertEqual(result['n'], 24)
        self.assertEqual(result['metrics']['best']['ba'], 0.5)
        self.assertEqual(result['metrics']['P4/l_out-15']['ba'], 1.0)
        self.assertEqual(result['wrong']['n'], 12)
        self.assertIsNone(result['wrong']['interval'])

    def test_rank_metrics_handle_ties(self):
        t = np.array([False, True, False, True])
        self.assertEqual(probes.rank_stats(t, np.zeros(4), np.ones(4)), (0.5, 0.5))
        self.assertEqual(probes.rank_stats(t, t.astype(float), np.ones(4)), (1.0, 1.0))


if __name__ == '__main__':
    unittest.main()
