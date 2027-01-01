"""Tests without a model: a Socrates who says what he is told. python3 -m unittest test_recovery"""
import json, tempfile, unittest
from pathlib import Path
import live, recover, receipts
from live import CLOSE, CALL, TAIL
JOB = dict(parts=[dict(text='Sort in.txt into a.txt.', out='a.txt', setup="printf '3\\n1\\n2\\n' > in.txt", test='test "$(cat a.txt)" = "$(printf \'1\\n2\\n3\')"'), dict(text='Reverse a.txt into b.txt.', out='b.txt', setup='true', test='test "$(cat b.txt)" = "$(printf \'3\\n2\\n1\')"')], request='Sort in.txt into a.txt. Reverse a.txt into b.txt.')
class Fake:
    """Commands in order, None for the final answer; a turn is 20 tokens with a thought of 10."""
    def __init__(self, say): self.say, self.new, self.log = list(say), 0, []
    def tokens(self, text): return [7] * (len(text) // 10 + 1)
    def ask(self, line):
        self.log.append(line)
        if line.startswith('load'): self.words, self.calls = [], []
        if line.startswith('run'):
            c = self.say.pop(0); self.words += [1] * 10 + [CLOSE] + ([CALL] if c else [5]) + [2] * 8
            if c: self.calls.append(dict(op='bash', args=dict(command=c)))
            n = int(line.split()[1])
            if n < 20: self.words = self.words[:len(self.words) - 20 + n]; return dict(words=list(self.words), calls=self.calls[:-1] if c else self.calls, stopped='length', action=None, written='x')
            return dict(words=list(self.words), calls=list(self.calls), stopped='action' if c else 'answer', action='bash', written='x')
        if line.startswith('answer'): self.words += [3] * 5 + TAIL
        return dict(words=list(getattr(self, 'words', [])))
def world(say, policy='ranked', cost=None, **k):
    d = Path(tempfile.mkdtemp()); s = Fake(say); L = live.Ledger(cost=cost); r = live.Runner(s, d, receipts.Journal(d / 'j'), dict(writes=3, turns=60)); job = live.Job(JOB); st, H = recover.solve(r, job, [9] * 50 + TAIL, policy, 1, L, **k); return d, s, L, job, st, H
class Recovery(unittest.TestCase):
    def test_right_at_once(self):
        d, s, L, job, st, H = world(['sort in.txt > a.txt', 'tac a.txt > b.txt', None]); self.assertTrue(job.final(st.world) and st.end == 'answered' and not H); self.assertEqual(receipts.check(d / 'j'), [])
    def test_going_on_is_the_failure_and_the_turn_is_the_first_wrong_one(self):
        d, s, L, job, st, H = world(['cat in.txt', 'sort -r in.txt > a.txt', 'tac a.txt > b.txt', 'sort in.txt > a.txt', 'tac a.txt > b.txt', None])
        self.assertEqual((H[0]['kind'], H[0]['part'], H[0]['turn'], H[0]['strategy'], H[0]['helped']), ('wrong output', 0, 1, 'RF', True)); self.assertTrue(job.final(st.world)); self.assertEqual(len(st.turns), 4)
    def test_may_mend_itself(self): self.assertFalse(world(['cat in.txt > a.txt', 'sort in.txt > a.txt', 'tac a.txt > b.txt', None])[5])
    def test_a_rejected_branch_leaves_no_files(self):
        d, s, L, job, st, H = world(['sort -r in.txt > a.txt; touch junk', 'tac a.txt > b.txt', 'sort in.txt > a.txt', 'tac a.txt > b.txt', None]); self.assertNotIn('junk', st.world.content()); self.assertTrue(job.final(st.world))
    def test_guard(self):
        d, s, L, job, st, H = world(["printf '1\\n' > in.txt", "printf '1\\n' > in.txt", 'cat in.txt', 'sort in.txt > a.txt', 'tac a.txt > b.txt', None]); self.assertEqual((H[0]['kind'], H[0]['strategy']), ('unread input', 'R5')); self.assertEqual(st.turns[0].held, ('in.txt',)); self.assertTrue(job.final(st.world)); self.assertIn('Not run', next(x for x in s.log if x.startswith('answer') and 'Not run' in x))
    def test_guard_lets_a_read_file_be_written_in_place(self): from world import unread; self.assertEqual(unread([('read', 'x'), ('write', 'x')], {'x'}, ()), []); self.assertEqual(unread([('write', 'x')], {'x'}, ()), ['x'])
    def test_what_a_command_did(self):
        from world import World, call, unread
        w = World(); w.run("printf '3\\n1\\n' > in.txt; mkdir d; echo 1 > d/e.txt")
        for c, bad in (('echo x > in.txt; cat in.txt', 1), ('cat in.txt; echo x > in.txt', 0), ('sort -o in.txt in.txt', 0), ('sed -i s/1/9/ in.txt', 0), ('rm in.txt', 1), ('echo 5 > t; mv t in.txt', 1), ("python3 -c \"open('in.txt','w').write('a')\"", 1), ('printf 1 | tee in.txt', 1), ('tac in.txt > out.txt', 0), ('echo 7 >> in.txt', 1), ('cd d && echo 1 > ../in.txt', 1), ('cd d && cat e.txt', 0), ('ls -la; date', 0), ("awk '{print > \"in.txt\"}' d/e.txt", 1)):
            b = World(copy=w); out, st, ops = call(b, dict(command=c)); self.assertEqual(st, 0, c); self.assertEqual(unread(ops, {'in.txt'}, ()), ['in.txt'] * bad, (c, ops)); b.close()
        self.assertEqual({f for _, f in ops}, {'in.txt', 'd/e.txt'}); w.close()
    def test_the_clock_is_not_shown(self):
        from world import World; import time; w = World(); w.run('echo 1 > a'); L = 'ls -la; date; stat a | grep Modify; ls -l --time-style=full-iso'; x = w.run(L); time.sleep(1.1); w.run('touch a'); self.assertEqual(x, w.run(L)); w.close()
    def test_no_recovery_goes_on(self):
        d, s, L, job, st, H = world(['sort -r in.txt > a.txt', 'tac a.txt > b.txt', None], 'none'); self.assertFalse(job.final(st.world)); self.assertEqual((st.end, H), ('answered', []))
    def test_budget_ends_it(self):
        d, s, L, job, st, H = world(['sort -r in.txt > a.txt', None] * 200, 'retry', cost=300); self.assertFalse(job.final(st.world)); self.assertLess(L.used()[0], 302)
    def test_going_round_in_circles(self):
        d, s, L, job, st, H = world(['cat in.txt'] * 3 + ['sort in.txt > a.txt', 'tac a.txt > b.txt', None]); self.assertEqual((H[0]['kind'], H[0]['turn'], H[0]['part']), ('repeats', 1, 0)); self.assertTrue(job.final(st.world))
    def test_first_run_is_shared(self):
        d = Path(tempfile.mkdtemp()); s = Fake(['sort -r in.txt > a.txt', None, 'sort in.txt > a.txt', 'tac a.txt > b.txt', None]); r = live.Runner(s, d, receipts.Journal(d / 'j'), dict(writes=3, turns=60)); job = live.Job(JOB); L = live.Ledger(); b = r.begin(job, [9] * 50 + TAIL); f = r.go(job, b, 57, 1, (.7, .8), L); st, H = recover.solve(r, job, None, 'ranked', 1, L, first=f); self.assertTrue(job.final(st.world)); self.assertEqual((len(H), receipts.check(d / 'j')), (1, []))
    def test_cut_in_the_middle_is_no_success(self):
        for cost, ok in ((66, True), (59, False)): d, s, L, job, st, H = world(['sort in.txt > a.txt', 'tac a.txt > b.txt', None], cost=cost); self.assertEqual((st.end == 'answered', L.used()[0] <= cost + 1), (ok, True), (cost, st.end, L.used()))
    def test_missing_tool_is_its_own_kind(self):
        d, s, L, job, st, H = world(['nosuchtool in.txt > a.txt', None, 'sort in.txt > a.txt', 'tac a.txt > b.txt', None]); self.assertEqual((H[0]['absent'], H[0]['strategy']), (['nosuchtool'], 'R6')); self.assertTrue(job.final(st.world))
    def test_tools_are_there(self): import world as w; self.assertIn('awk', w.preflight()); self.assertEqual(w.absent("bash: line 1: bc: command not found\nbash: line 1: [02468]: command not found\ncat: x.txt: No such file"), ['bc'])
    def test_edit_in_place_unread(self):
        J = dict(parts=[dict(text='Remove line 1 of in.txt.', out='in.txt', edit=True, setup=JOB['parts'][0]['setup'], test='test "$(cat in.txt)" = "$(printf \'1\n2\')"')], request='x')
        for c, kind in (("printf '5\\n' > in.txt", 'unread input'), ('sed -i 2d in.txt', None), ('echo 4 >> in.txt', None)):
            d = Path(tempfile.mkdtemp()); r = live.Runner(Fake([c, None]), d, receipts.Journal(d / 'j'), dict(writes=3, turns=1)); job = live.Job(J); st = r.go(job, r.begin(job, [9] * 57), 57, 1, (.7, .8), live.Ledger(), stop=True); self.assertEqual(st.failure and st.failure['kind'], kind, c)
        r = live.Runner(Fake(["printf '5\\n' > in.txt", 'cat in.txt', 'sed -i 1d in.txt', None]), d, receipts.Journal(d / 'j2'), dict(writes=3, turns=60)); st = r.go(job, r.begin(job, [9] * 57), 57, 1, (.7, .8), live.Ledger(), guard=True); self.assertEqual((st.turns[0].held, st.end, job.final(st.world)), (('in.txt',), 'answered', True))
    def test_rewind_is_in_the_receipts(self):
        d, s, L, job, st, H = world(['cat in.txt', 'sort -r in.txt > a.txt', 'tac a.txt > b.txt', 'sort in.txt > a.txt', 'tac a.txt > b.txt', None]); R = {r['hash']: r for r in map(json.loads, (d / 'j' / 'receipts.jsonl').read_text().splitlines())}; w = next(r for r in R.values() if r['kind'] == 'rewind'); self.assertEqual((w['strategy'], w['turn'], w['word'], R[w['parent']]['n'], sorted(w['files'])), ('RF', 1, 0, 0, ['in.txt'])); self.assertEqual(R[w['left']]['n'], 2)
        self.assertEqual(receipts.check(d / 'j'), []); (d / 'j' / 'blobs' / next(iter(w['files'].values()))).write_text('x'); self.assertTrue(any('file in.txt' in x for x in receipts.check(d / 'j')))
    def test_order_comes_from_the_matrix(self):
        import rank; rows = [dict(key=[str(i), 1, n], eligible=True, kind='wrong output', helped=h, cost=c) for i in range(4) for n, h, c in (('R0', i < 2, 1000), ('RF', i < 2, 100), ('R4', False, 100), ('R7', i < 3, 100))]; A, D, order, fixed, n = rank.rank(rows, recover.S); self.assertEqual((order['wrong output'], fixed, n), (['R7', 'RF', 'R0'], 'R7', 4))
    def test_guard_keeps_given_files_also_when_read(self):
        say = ['cat in.txt', 'sort -o in.txt in.txt', 'sort in.txt > a.txt', 'tac a.txt > b.txt', None]
        for g in (True, False): d = Path(tempfile.mkdtemp()); r = live.Runner(Fake(say), d, receipts.Journal(d / 'j'), dict(writes=3, turns=60)); job = live.Job(JOB); st = r.go(job, r.begin(job, [9] * 57), 57, 1, (.7, .8), live.Ledger(), guard=g, stop=False); self.assertEqual((st.turns[1].would, bool(st.turns[1].held), job.final(st.world)), (('in.txt',), g, g))
    def test_two_wordings_one_duty(self):
        import tasks2
        for j in tasks2.build('dev2') + tasks2.build('confirm') + tasks2.build('probe'):
            for p in j['parts']:
                self.assertTrue(p['out'] in j['contract'] and p['out'] in p['text'] and all(x in j['contract'] for x in p['inputs']), p); self.assertFalse(any(w in p['contract'] for w in ('sort ', 'sed', 'awk', 'grep', 'python', 'command')), p['contract'])
            self.assertEqual(set(__import__('re').findall(r'\d+', j['request'])) - set(__import__('re').findall(r'\d+', j['contract'])), set(), j['id'])
    def test_facts_are_seen_things(self):
        d, s, L, job, st, H = world(['sort -r in.txt > a.txt', None, 'sort in.txt > a.txt', 'tac a.txt > b.txt', None], 'fixed:R6'); self.assertTrue(job.final(st.world)); F = recover.Facts(); F.all = [dict(absent=['bc'], part=0, kind='wrong output', file='a.txt', commands=['c'], got='3\n')]; self.assertIn('held:\n3\nThat did not pass', F.text(0)); self.assertIn('Not installed here: bc.', F.text(0))
    def test_same_wrong_file_twice_changes_what_is_said(self):
        bad = ['sort -r in.txt > a.txt', None]; d, s, L, job, st, H = world(bad * 4 + ['sort in.txt > a.txt', 'tac a.txt > b.txt', None], 'rules'); self.assertEqual([h['strategy'] for h in H], ['RF', 'R1', 'R7', 'R6'])
    def test_compaction(self):
        d, s, L, job, st, H = world(['sort in.txt > a.txt', None, 'tac a.txt > b.txt', None], 'ranked'); C = recover.compaction(lambda t: [9] * 30); r = live.Runner(Fake([]), d, receipts.Journal(d / 'k'), dict(writes=3, turns=60)); b = r.begin(job, [9] * 57); half = live.State(st.tokens, st.turns[:1], st.turns[0].after, 'context', None, b); half = live.replace(half, head=b.head); c = C(r, job, half); self.assertEqual((c.turns, c.read), ((), frozenset({'in.txt'}))); self.assertTrue(job.passed(c.world)[0]); self.assertEqual(receipts.check(d / 'k'), [])
    def test_changed_receipt_is_found(self):
        d = world(['sort in.txt > a.txt', 'tac a.txt > b.txt', None])[0]; p = d / 'j' / 'receipts.jsonl'; p.write_text(p.read_text().replace('"n":1', '"n":2')); self.assertTrue(receipts.check(d / 'j'))
if __name__ == '__main__': unittest.main()
