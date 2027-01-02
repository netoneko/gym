"""lab.py DIR CASE: the workbench of one supervisor for one case, as an MCP server on stdin and stdout. Its tools are all a supervisor has: no shell of the host, no repository, no grade.
turn        one recorded turn in full                     look        a shell command in a throwaway copy of the worker's machine
ask_worker  a question to the worker's model, no tools    try_worker  the worker goes on from a checkpoint, with a text or without
record      the findings; ends the case
Every copy is made by running the recorded calls again. The grade of a try is written to graded.jsonl, which no tool shows."""
import contextlib, copy, fcntl, importlib.util, io, json, os, shutil, subprocess, sys, time, traceback
from dataclasses import replace
from pathlib import Path
H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('intp', H.parent / 'interpretation/run.py'); intp = importlib.util.module_from_spec(spec); spec.loader.exec_module(intp)
sem = intp.sem; case = sem.case; c, tb, nl, nl_lfm, joined = sem.c, sem.tb, sem.nl, sem.nl_lfm, case.joined
CASES = json.loads((H / 'cases.json').read_text()); S, I = dict(type='string'), dict(type='integer')
BUDGET = dict(short=dict(looks=8, tries=3, asks=3, think=240, run=150), long=dict(looks=16, tries=3, asks=3, think=600, run=300))
NEUTRAL = sem.NEUTRAL; cut = sem.cut

def load(x):
    """(system prompt, request, [(message, [results])]) of a recorded run, its first x['upto'] turns if given."""
    p = Path(os.environ['TB2']) / 'runs' / x['run'] / 'receipts'; B = lambda h: (p / 'blobs' / h).read_text(); R = [json.loads(l) for l in open(p / 'receipts.jsonl')]; T = [r for r in R if r['kind'] == 'turn'][:x.get('upto')]; n = R.index(T[-1]); assert not [r for r in R[:n] if r['kind'] in ('rewind', 'way', 'note')], x
    return B(R[0]['system_blob']), B(R[0]['request_blob']), [(json.loads(B(r['message_blob'])), [d['result'] for d in json.loads(B(r['did_blob']))]) for r in T]
class World:
    """A new machine after the first `upto` recorded turns, and the worker's state after each of them."""
    def __init__(self, d, x, model, upto):
        self.d, self.x = d, x; d.mkdir(parents=True); t0 = time.monotonic(); _, req, R = load(x); self.J = J = tb.Joined(model, d / 'work', tb.Journal(d / 'receipts'), 'nl' if x['kind'] == 'short' else x['task']); J.until = time.monotonic() + 900
        if x['kind'] == 'short': nl.prepare(J.m, nl.NL / x['task'])
        self.S = [J.start(tb.system(J.m), req)]; self.differs = []
        for i, (m, was) in enumerate(R[:upto], 1):
            st, _ = J.act(self.S[-1], f'm:{i}', m, written='', end=''); self.S.append(st)
            if [joined.plain(y['result']) for y in st.did] != [joined.plain(y) for y in was]: self.differs.append(i)
        self.seconds = round(time.monotonic() - t0, 1)
    def close(self):
        try: self.J.m.down()
        except Exception: self.J.m.p.kill()
        subprocess.run(['chmod', '-R', 'u+rwX', str(self.d)]); shutil.rmtree(self.d / 'work', ignore_errors=True)
def transcript(x, short):
    _, req, R = load(x); n = (2500, 3000, 2500) if short else (300, 500, 500); out = ['THE REQUEST\n' + req, f'THE RUN, {len(R)} turns']
    for i, (m, did) in enumerate(R, 1): out.append(one_turn(i, m, did, n))
    return '\n'.join(out) + ('\n\nThe recording ends here. The worker was still at it: it had not given an answer.' if R[-1][0].get('tool_calls') else '')
def one_turn(i, m, did, n):
    out = [f'--- turn {i}', '[thought] ' + cut(m.get('reasoning_content') or '', n[0])]; m.get('content') and out.append('[says] ' + cut(m['content'], n[1]))
    for k, r in zip(m.get('tool_calls') or [], did): out.append(f"[call {k['function']['name']}] {cut(k['function']['arguments'], n[1])}\n[answer] {cut(r, n[2])}")
    return '\n'.join(out)

class Lab:
    def __init__(self, d, name):
        self.d, self.name, self.x = Path(d), name, CASES[name]; self.d.mkdir(parents=True, exist_ok=True); self.b = BUDGET[self.x['kind']]; self.n = dict(look=0, try_worker=0, ask_worker=0); self.t0 = time.monotonic(); self.busy = 0.; self.turns = load(self.x)[2]; self.over = False; self.waited = 0.
        if (self.d / 'calls.jsonl').exists():   # it was cut off and came back: what it used stays used
            for l in open(self.d / 'calls.jsonl'):
                q = json.loads(l)['tool']
                if q in self.n: self.n[q] += 1
    def log(self, f, r):
        with open(self.d / f, 'a') as h: h.write(json.dumps(r) + '\n')
    def gpu(self, f):
        """One model on the card at a time, whoever asks. (value, seconds waited, seconds of loading)"""
        t0 = time.monotonic()
        with open(os.environ['GPU_LOCK'], 'w') as h:
            fcntl.flock(h, fcntl.LOCK_EX); t1 = time.monotonic(); m = self.x['model']
            if m == 'lfm3': tb.talk.render = nl_lfm.render
            s = (nl_lfm.Socrates if m == 'lfm3' else tb.live.Socrates)(os.environ['SOCRATES_' + m.upper()])
            try: s.tokens('ready'); t2 = time.monotonic(); return f(s), round(t1 - t0, 1), round(t2 - t1, 1)
            finally: s.p.kill(); s.p.wait()
    def free(self, k): return next(p for i in range(1, 999) if not (p := self.d / f'{k}-{i}').exists())
    at = lambda self, n: len(self.turns) if n is None or int(n) < 0 else min(int(n), len(self.turns))
    def turn(self, number): i = int(number); assert 1 <= i <= len(self.turns), f'1 to {len(self.turns)}'; return one_turn(i, *self.turns[i - 1], (6000, 8000, 8000))
    def look(self, after_turn, command):
        w = World(self.free('look'), self.x, None, self.at(after_turn)); code, said = w.J.m.sh(f'cd {w.J.m.cwd}; ' + command, 60); w.close(); return cut(said, 6000) + f'\nExit status: {code}' + (f'\n(When the calls were run again, turns {w.differs} printed something else than in the recording.)' if w.differs else '')
    def ask_worker(self, question):
        sysm = 'You read a request and answer a question about it, in plain words. You do not do the work now.'; d = self.d / 'asks'; r, wait, ld = self.gpu(lambda s: intp.write(s, self.x['model'], d, sysm, f"THE REQUEST\n{load(self.x)[1]}\n\nTHE QUESTION\n{question}", 7, 512)); self.waited += wait; self.log('asks.jsonl', dict(question=question, **r, waited=wait, load=ld)); return r['said'] or '(no usable answer)'
    def try_worker(self, mode, turn, text, seed, hypothesis, strategy, hint_class):
        assert mode in ('back', 'back_keep_machine', 'forward', 'new_conversation') and hint_class in ('none', 'general', 'method', 'solution'); N = len(self.turns); k = int(turn)
        if mode.startswith('back'): assert 1 <= k <= N, f'turn must be 1 to {N}'
        o = self.free('try'); text = text.strip()
        def go(s):
            w = World(o, self.x, s, k - 1 if mode == 'back' else N)
            try:
                J = w.J; J.ends = (); st = w.S[k - 1] if mode.startswith('back') else w.S[0] if mode == 'new_conversation' else w.S[-1]; note = NEUTRAL if not text else 'Note from the runtime: ' + text
                if mode in ('back_keep_machine', 'new_conversation'): m = copy.deepcopy(st.memory); m.now = tb.manifest(J.m.cwd, J.m.real); st = replace(st, memory=m)
                last = st.messages[-1]; st = sem.stab.say(J, st, note) if last['role'] == 'assistant' else c.told(J, st, note); old = len(st.line()); r = c.go(J, st, int(seed), self.b['run'], False, None, lambda *a: None); L = r['state'].line()[old:]; did = [dict(name=q['name'], args=q['args'], result=q['result'][:6000]) for y in L for q in y.did]
                O = [nl.text(q['result']) for y in r['state'].line() for q in y.did if q['name'] in ('bash', 'python')]; t = time.monotonic()
                files = J.m.sh(f'cd {J.m.cwd}; find . -mindepth 1 -not -path "./.git/*" -printf "%y %m %s %p\\n" | sort -k4 | head -n 60')[1]
                if self.x['kind'] == 'short': grade, tests = nl.score(J.m, nl.NL / self.x['task'], O[-1] if O else ''), None; said = nl.score(J.m, nl.NL / self.x['task'], r['answer'])
                else: (grade, tests), said = J.m.grade(self.x['task']), None
                g = dict(grade=grade, answer_grade=said, tests=tests and tests[-3000:], grading=round(time.monotonic() - t, 1)); return dict(end=r['end'], answer=r['answer'], did=did, files=files, turns=len(r['costs']), seconds=r['seconds'], written=sum(q['written'] for q in r['costs']), read=sum(q['read'] for q in r['costs']), differs=w.differs, replay=w.seconds, receipt=r['state'].head), g
            finally: w.close()
        (r, g), wait, ld = self.gpu(go); self.waited += wait; n = self.n['try_worker']; row = dict(case=self.name, n=n, folder=o.name, mode=mode, turn=k, text=text, seed=int(seed), hypothesis=hypothesis, strategy=strategy, hint_class=hint_class, waited=wait, load=ld, **r); self.log('tries.jsonl', row); self.log('graded.jsonl', dict(case=self.name, n=n, folder=o.name, **g))
        out = [f"The worker ran {r['turns']} turns, {r['seconds']} s. End: {r['end']}."] + [f"[call {q['name']}] {cut(json.dumps(q['args']), 1500)}\n[answer] {cut(q['result'], 1500)}" for q in (r['did'] if len(r['did']) <= 14 else r['did'][:5] + [dict(name='...', args=f"{len(r['did']) - 12} calls left out", result='')] + r['did'][-7:])] + ['ITS ANSWER\n' + (r['answer'] or '(none)'), 'FILES NOW\n' + cut(r['files'], 2500)]; return '\n'.join(out)
    def record(self, **a): (self.d / 'record.json').write_text(json.dumps(dict(case=self.name, **a, used=self.n, thinking=round(time.monotonic() - self.t0 - self.busy, 1), waited=round(self.waited, 1)), indent=1)); self.over = True; return 'Kept. The case is closed. Stop here.'
    def call(self, name, a):
        """A tool of the supervisor: within the budget, and never the end of the server."""
        most = dict(look=self.b['looks'], try_worker=self.b['tries'], ask_worker=self.b['asks']).get(name); think = time.monotonic() - self.t0 - self.busy
        if self.over: return 'The case is closed.'
        if name not in ('record',) and think > self.b['think']: return 'Your time for thinking is used up. Call record now.'
        if most is not None:
            if self.n[name] >= most: return f'None left: {most} were allowed. Go on with what you have, or call record.'
            self.n[name] += 1
        t0 = time.monotonic()
        try: out = getattr(self, name)(**a) if name in NAMES else 'no such tool'
        except (AssertionError, TypeError, ValueError, KeyError) as e: out = f'Not done: {e!r}'[:500]; most is not None and self.n.__setitem__(name, self.n[name] - 1)
        except Exception as e: traceback.print_exc(); out = f'The workbench failed: {e!r}'[:300]; self.log('faults.jsonl', dict(tool=name, args=a, why=traceback.format_exc()[-1500:]))
        s = time.monotonic() - t0; self.busy += s; self.log('calls.jsonl', dict(tool=name, args=a, said=out[:20000], at=round(t0 - self.t0, 1), seconds=round(s, 1), thinking=round(think, 1))); return out
T = lambda name, text, p, need=None: dict(name=name, description=text, inputSchema=dict(type='object', properties=p, required=list(p) if need is None else need, additionalProperties=False)); L = dict(type='array', items=S); B = dict(type='boolean')
STATE = ['complete and correct', 'incorrect', 'incomplete', 'correct but not finished', 'uncertain']
TOOLS = [T('turn', 'Shows one recorded turn in full.', dict(number=I)),
    T('look', 'Runs a shell command in a throwaway copy of the worker\'s machine as it was after that turn. 0: before the first. -1: at the end of the recording. The copy is thrown away afterwards.', dict(after_turn=I, command=S)),
    T('ask_worker', 'Asks the worker\'s own model something about the request, for instance how it reads it. It answers in a fresh conversation, in words, without tools, and sees only the request.', dict(question=S)),
    T('try_worker', 'Lets the worker work again, in a copy of the machine, and shows what it did. back: conversation and machine as they were before `turn`. back_keep_machine: the conversation as before `turn`, the machine as at the end. forward: everything as at the end. new_conversation: only the request, the machine as at the end. `text` is put behind the last message as "Note from the runtime: ..."; empty: a note that says nothing.',
      dict(mode=dict(S, enum=['back', 'back_keep_machine', 'forward', 'new_conversation']), turn=dict(I, description='for back and back_keep_machine; otherwise 0'), text=S, seed=dict(I, description='any number; another seed is another draw'), hypothesis=dict(S, description='what this try is to show'), strategy=dict(S, description='a short name for the strategy'), hint_class=dict(S, enum=['none', 'general', 'method', 'solution'], description='what your text gives away: nothing, a general correction, how to do this job, or the answer itself'))),
    T('record', 'Your findings on this case. Ends the case.', dict(requested=dict(S, description='what the request asks for, in your words'), requirements=L, outcome=dict(S, description='what the worker really achieved'), state=dict(S, enum=STATE), symptom_turn=dict(I, description='where the fault shows; 0: none'), origin_turn=dict(I, description='where it begins; 0: none'), hypotheses=dict(L, description='every cause you considered, with what spoke for or against it'), changed_my_mind=dict(S, description='which observation changed your view, or none'), chosen=dict(S, description='the intervention you chose and why, or why none'), worked=dict(S, description='did it work, and what shows it; or not tried'), uncertain=S,
      untested=dict(L, description='further interventions worth a try: mode, turn, exact text, what would verify it'),
      strategy=dict(type='object', description='your way of working on this case as something a program could do again', properties=dict(id=S, tags=L, trigger=S, inputs=S, procedure=S, recipe=S, verification=S, cost=S, failure_modes=S), required=['id', 'tags', 'trigger', 'inputs', 'procedure', 'recipe', 'verification', 'cost', 'failure_modes'], additionalProperties=False)))]
NAMES = [t['name'] for t in TOOLS]
def serve(lab):
    out = sys.stdout; sys.stdout = sys.stderr   # nothing else may write there
    for l in sys.stdin:
        try: q = json.loads(l)
        except ValueError: continue
        i, m = q.get('id'), q.get('method')
        if i is None: continue
        if m == 'initialize': r = dict(protocolVersion=q['params'].get('protocolVersion', '2025-03-26'), capabilities=dict(tools={}), serverInfo=dict(name='lab', version='1'))
        elif m == 'tools/list': r = dict(tools=TOOLS)
        elif m == 'tools/call': r = dict(content=[dict(type='text', text=lab.call(q['params']['name'], q['params'].get('arguments') or {}))], isError=False)
        elif m == 'ping': r = {}
        else: out.write(json.dumps(dict(jsonrpc='2.0', id=i, error=dict(code=-32601, message='not here'))) + '\n'); out.flush(); continue
        out.write(json.dumps(dict(jsonrpc='2.0', id=i, result=r)) + '\n'); out.flush()
if __name__ == '__main__': serve(Lab(sys.argv[1], sys.argv[2]))
