import json
import tarfile
import unittest
from pathlib import Path
from plan import *

class TestPlan(unittest.TestCase):
    def test_grid(self):
        for stage, count in (("screen", 90), ("temperature", 180)):
            rows = grid(stage)
            self.assertEqual(len(rows), count)
            self.assertEqual(len({r.key for r in rows}), count)
            self.assertEqual(rows, grid(stage))
            for name in NAMES:
                self.assertEqual({r.arm for r in rows if r.case == name}, set(ARMS))

    def test_frozen_receipts(self):
        # No extraction or execution of recorded commands; inspect only the public request.
        repo = HERE.parent.parent
        with tarfile.open(repo / "evidence/rules/receipts.tar.xz") as archive:
            for name in NAMES:
                x = CASES[name]
                prefix = x["run"].removeprefix("rules/") + "/receipts/"
                receipts = [json.loads(l) for l in archive.extractfile(prefix+"receipts.jsonl")]
                self.assertTrue(any(r["kind"] == "turn" for r in receipts))
                begin = receipts[0]
                req = archive.extractfile(prefix+"blobs/"+begin["request_blob"]).read().decode()
                for clause in CLAUSES[x["task"]]:
                    self.assertIn(clause, req)

    def test_contrasts(self):
        for name in NAMES:
            r0, r1, r2, r3, r4 = [trial(name, a, 101, .7) for a in ARMS]
            self.assertEqual(r0.text, r1.text)
            self.assertEqual(r1.turn, r2.turn)
            self.assertEqual(r2.turn, r3.turn)
            self.assertEqual(r4.mode, "new_conversation")
            self.assertEqual(r1.seed, r4.seed)
            self.assertNotEqual(r2.text, r3.text)

    def test_gate(self):
        self.assertEqual(terminal_gate(True), "stop")
        self.assertEqual(terminal_gate(False), "continue")
        self.assertEqual(terminal_gate(None), "abstain")
        self.assertEqual(terminal_gate(1), "abstain")

    def test_scope(self):
        with self.assertRaises(ValueError):
            trial("case-7", "R1", 101, .7)

if __name__ == "__main__":
    unittest.main()
