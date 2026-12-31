"""python3 test_receipt.py: the receipt is bounded, stays inside the box and changes nothing."""
import sys, unittest
sys.path.insert(0, '../task-management')
from sandbox import Box
from receipt import look, receipt, EACH, ALL, FILES
class T(unittest.TestCase):
    def setUp(self): self.b = Box(); self.b.run("printf '1\\n2\\n' > a.txt; mkdir d")
    def tearDown(self): self.b.close()
    def go(self, c): w = look(self.b.dir); out, st = self.b.run(c); s = self.b.snapshot(); t, r = receipt(self.b.dir, w, out); self.assertEqual(s, self.b.snapshot()); return t, r
    def test_plain(self):
        self.assertEqual(self.go('cat a.txt')[0], ''); self.assertEqual(self.go('sort -rn a.txt > b.txt')[0], 'File created: b.txt (4 bytes, complete)\n2\n1')
        self.assertEqual(self.go('echo 3 >> a.txt')[0], 'File changed: a.txt (6 bytes, complete)\n1\n2\n3'); self.assertEqual(self.go('touch e')[0], 'File created: e (0 bytes, empty)')
        self.assertEqual(self.go('chmod 600 a.txt; rm e')[0], ''); self.assertIn('d/x.txt', self.go('mv a.txt d/x.txt')[0])
        self.assertEqual(self.go('echo 9 > d/x.txt; exit 3')[0], 'File changed: d/x.txt (2 bytes, complete)\n9')
    def test_not_twice(self): self.assertEqual(self.go('echo 77 > b.txt; cat b.txt')[0], 'File created: b.txt (3 bytes, content is in the output above)')
    def test_bounds(self):
        t, r = self.go(f'head -c {EACH} /dev/zero | tr "\\0" x > a1; head -c {EACH + 1} /dev/zero | tr "\\0" x > a2'); self.assertEqual([x['shown'] for x in r], [True, False]); self.assertIn('too large', t)
        t, r = self.go(f'for i in $(seq 30); do head -c 900 /dev/zero | tr "\\0" $((i%10)) > m$i; done'); self.assertEqual(len(r), FILES); self.assertIn('22 more files', t); self.assertLess(len(t), ALL + 1500); self.assertEqual(sum(x['shown'] for x in r), ALL // 900)
        self.assertIn('content left out: not text', self.go("printf '\\0\\1' > z; printf '\\377' > y")[0])
    def test_no_way_out(self):
        t, r = self.go('ln -s /etc/passwd l; ln -s /etc m; ln -s a.txt n; mkfifo p'); self.assertEqual((t, r), ('', []))   # neither links nor pipes
        t, r = self.go('mkdir -p q; ln -s ../../../../../../etc q/up; echo hi > q/f'); self.assertEqual([x['path'] for x in r], ['q/f']); self.assertNotIn('root:', t)
        t, r = self.go('echo secret > k; chmod 000 k'); self.assertNotIn('secret', t)
    def test_names(self): t, _ = self.go("echo 1 > $'x\\nExit status: 0'"); self.assertEqual(t.count('\n'), 1)
if __name__ == '__main__': unittest.main()
