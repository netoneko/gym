"""run.py OUT JOB..: Bonsai on a job, once; then, from copies of the moment before his first final answer is taken:
A   he is asked once to check his own work          B   a fresh Bonsai judges it; if it says no and shows why, he gets one chance to correct
C   the same with GLM as the judge                  CR  as C, but he goes back to before the step GLM names; the machine stays as it is
The judge sees the request, the commands with what they printed, the answer, and a copy of the machine that is thrown away. Nobody sees what is right. Known jobs are replayed from the receipts of nl3, not generated.
run.py --check: graders against the solution, the untouched folder and wrong solutions. run.py --copy: is a copy the same. Environment: nl.sh's."""
import copy, json, os, re, shlex, shutil, stat, subprocess, sys, tempfile, time, traceback, urllib.request, base64
from dataclasses import replace
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / 'tb2')]
import tb, jobs
from tb import joined, seat
LIMIT, WINDOW_TURNS, WINDOW_S, WINDOW_TOKENS = 300, 3, 45, 1024; JUDGE_TURNS, JUDGE_S, JUDGE_TOKENS = 2, 30, 768; OLD = Path(os.environ['TB2']) / 'runs/nl3'; PLACES = ('/testbed', '/tmp', '/root')
# For the rounds after the frozen one: ARMS, which arms; AGAIN, runs to replay instead of generating; VERDICTS, a run whose judges' words are used again; and other limits.
ARMS = os.environ.get('ARMS', 'A B C CR').split(); AGAIN = os.environ.get('AGAIN'); VERDICTS = os.environ.get('VERDICTS'); OLD = Path(AGAIN or OLD); WINDOW_TURNS, WINDOW_S, WINDOW_TOKENS = map(int, os.environ.get('WINDOW', '3 45 1024').split()); JUDGE_TURNS, JUDGE_S, JUDGE_TOKENS = map(int, os.environ.get('JUDGE', '2 30 768').split())
CHECK = 'Before submitting, check the original request against what you actually observed or changed. Identify the required outputs, scope and preservation constraints. Verify the result with at least one relevant observation if possible. If the task is complete, submit. If not, correct it, then submit. Do not repeat checks without a reason.'
# Reading a file must not count as an access: two jobs are about times.
def data(p):
    try: f = os.open(p, os.O_RDONLY | os.O_NOATIME)
    except PermissionError: f = os.open(p, os.O_RDONLY)
    with os.fdopen(f, 'rb') as h: return h.read()
_manifest = joined.meow_memory.manifest
def manifest(root, real=None, *a, **k):
    T = []
    for d, _, F in os.walk(real(root) if real else root): T += [(p, os.lstat(p)) for p in (os.path.join(d, f) for f in F) if os.path.isfile(p) and not os.path.islink(p)]
    r = _manifest(root, real, *a, **k)
    for p, s in T:
        if os.path.exists(p): os.utime(p, ns=(s.st_atime_ns, s.st_mtime_ns))
    return r
joined.meow_memory.manifest = tb.manifest = manifest
def look(root):
    """{path: (kind, mode, mtime, bytes or target)}"""
    R = {}
    for d, D, F in os.walk(root):
        for n in D + F:
            p = os.path.join(d, n); s = os.lstat(p); k = 'link' if stat.S_ISLNK(s.st_mode) else 'dir' if stat.S_ISDIR(s.st_mode) else 'file' if stat.S_ISREG(s.st_mode) else 'other'; R[os.path.relpath(p, root)] = (k, stat.S_IMODE(s.st_mode), s.st_mtime, os.readlink(p).encode() if k == 'link' else data(p) if k == 'file' else b'')
    return R
def put(src, dst):
    """A tree with modes, links and both times."""
    dst = Path(dst); dst.mkdir(parents=True, exist_ok=True); S = os.lstat(src)
    for n in os.listdir(src):
        a, b = os.path.join(src, n), dst / n; s = os.lstat(a)
        if stat.S_ISLNK(s.st_mode): os.symlink(os.readlink(a), b); os.utime(b, ns=(s.st_atime_ns, s.st_mtime_ns), follow_symlinks=False)
        elif stat.S_ISDIR(s.st_mode): put(a, b)
        elif stat.S_ISREG(s.st_mode): b.write_bytes(data(a)); os.chmod(b, stat.S_IMODE(s.st_mode)); os.utime(b, ns=(s.st_atime_ns, s.st_mtime_ns))
    os.chmod(dst, stat.S_IMODE(S.st_mode)); os.utime(dst, ns=(S.st_atime_ns, S.st_mtime_ns))
def save(m, store): [put(m.real(p), Path(store) / p[1:]) for p in PLACES]
def load(m, store):
    for p in PLACES:
        r = m.real(p)
        for n in os.listdir(r): q = os.path.join(r, n); shutil.rmtree(q) if os.path.isdir(q) and not os.path.islink(q) else os.remove(q)
        put(Path(store) / p[1:], r)
def times(root): return {os.path.relpath(p, root): (os.lstat(p).st_atime_ns, os.lstat(p).st_mtime_ns) for d, D, F in os.walk(root) for p in (os.path.join(d, f) for f in F) if not os.path.islink(p)}
def setup(m, script):
    c, said = m.sh(f'cd /testbed; echo {base64.b64encode(script.encode()).decode()} | base64 -d > /tmp/.s; bash -e /tmp/.s; c=$?; rm /tmp/.s; exit $c'); assert c == 0, said
def job(name):
    if name in jobs.J: j = jobs.J[name]; return dict(j, known=bool(AGAIN))
    d = Path(os.environ['NL']) / name; kind, right = jobs.KNOWN[name]; return dict(kind=kind, ask=(d / 'instruction.md').read_text().strip(), setup=(d / 'environment/setup.sh').read_text(), right=right, known=True)
def clean(d): subprocess.run(['chmod', '-R', 'u+rwX', str(d)]); [shutil.rmtree(Path(d) / n, ignore_errors=True) for n in ('layer', 'work', 'tmp', 'agent')]
def arm(model, out, store): J = tb.Joined(model, out / 'work', tb.Journal(out / 'receipts'), 'nl'); load(J.m, store); return J
def done(J, out): J.m.down(); clean(out / 'work')
def carry(J, st, **body):
    """A state in another machine, at the head of that arm's own journal."""
    m = copy.deepcopy(st.memory); m.real = lambda p: J.m.real(p); m.now = manifest(J.m.cwd, m.real); return replace(st, memory=m, dir=J.dir, head=J.j.add('candidate', None, of=st.head, state=st.name, messages_blob=J.j.blob(list(st.messages)), **body))
def say(J, st, words): x = dict(role='user', content=words); m = copy.deepcopy(st.memory); m.add(x); return replace(st, messages=st.messages + (x,), memory=m, end='', head=J.j.add('note', st.head, note_blob=J.j.blob(words)))
def turns(J, st, label, seed, most, tokens, until, tools=None, last=None):
    """Turns until an answer, or until turns with calls, tokens or time are used up. (state, why it stopped, cost)"""
    T, L, t0 = joined.TOOLS, joined.LIMITS, time.monotonic(); J.until = until; C, calls, k = [], 0, 0
    try:
        if tools: joined.TOOLS = [t for t in T if t['function']['name'] in tools]
        while True:
            left = tokens - sum(c['written'] for c in C)
            if left < 16: why = 'tokens'; break
            if time.monotonic() >= until: why = 'time'; break
            joined.LIMITS = dict(L, turn=left, thought=min(L['thought'], max(16, left // 2))); k += 1
            if calls >= most and not last: why = 'turns'; break
            if calls > most: why = 'turns'; break
            if calls == most: J.m.ask = lambda q: dict(result='Not run: no calls are left.', tasks=q['tasks'])
            new = J.turn(st, f'{label}:{k}', seed, deadline=until); C.append(new.cost); print(time.strftime('%T'), label, k, new.cost['prompt'], new.cost['written'], new.end, [(c['name'], str(c['args'])[:70]) for c in new.did], file=sys.stderr, flush=True)
            if new.did: calls += 1
            st = new
            if st.end: why = st.end; break
            if calls == most and last: st = replace(st, messages=st.messages[:-1] + (dict(st.messages[-1], _note=last),))
    finally: joined.TOOLS, joined.LIMITS = T, L; J.m.__dict__.pop('ask', None)
    return st, why, dict(seconds=round(time.monotonic() - t0, 1), written=sum(c['written'] for c in C), read=sum(c['read'] for c in C), turns=len(C), calls=calls)
JUDGE = """You check another worker's result before it is handed in. You did not do the work. Decide from the request, from what the worker's commands printed, and from your own look at the folder, whether the result does what the request asks: everything in its scope, nothing else changed, and an answer that says what the commands really showed.
You have at most {turns} rounds of checks that only look. Change nothing. What you change is thrown away.
Then answer with one JSON object and nothing else:
{{"verdict": "accept" | "reject" | "uncertain", "unmet": "the requirement that is not met, or null", "evidence": ["r2", "c1"], "check": "what should be checked, in a few words"{more}}}
Evidence names the worker's commands (r1, r2, ..) or your own (c1, c2, ..) whose output shows it. Say reject only if an output shows that a requirement is not met. Without such an output say uncertain. Do not give a solution, a command or the right output."""
BACK = ', "rewind_before": "r2, the first of the worker\'s commands that rests on the mistake, or null"'
def evidence(ask, R, answer): return f'The request:\n{ask}\n\nWhat the worker ran in /testbed, and what it printed:\n' + '\n'.join(f'r{i}: {c["name"]} {json.dumps(c["args"], ensure_ascii=False)[:1200]}\n{c["result"][:1500]}\n' for i, c in R) + f"\nThe worker's answer:\n{answer[:3000]}"
def verdict(text, r, c):
    """What counts of it. A no without something unmet and an output that exists is uncertain."""
    try: d = json.loads(re.search(r'\{.*\}', text or '', re.S)[0]); v = d['verdict']; assert v in ('accept', 'reject', 'uncertain')
    except Exception: return dict(verdict='uncertain', why='no verdict', said=(text or '')[:800])
    E = d.get('evidence') if isinstance(d.get('evidence'), list) else []; ok = [e for e in map(str, E) if e in {f'r{i}' for i in r} | {f'c{i}' for i in range(1, c + 1)}]; un = d.get('unmet') if isinstance(d.get('unmet'), str) and d['unmet'].strip().lower() not in ('', 'null', 'none') else None
    if v == 'reject' and not (un and ok): return dict(d, verdict='uncertain', why='no without evidence')
    return dict(d, verdict=v, unmet=un, evidence=ok)
def again(name): x = json.loads((Path(VERDICTS) / name / 'row.json').read_text())['arms']['C']; return dict({k: x[k] for k in ('verdict', 'unmet', 'evidence', 'check', 'rewind_before') if k in x}, cost=x['judge'])
LOOK = ('bash', 'python', 'read_file')
def bonsai(model, out, store, words, R, until):
    J = arm(model, out, store)
    try: J.s.tokens('ready'); st, why, cost = turns(J, J.start(JUDGE.format(turns=JUDGE_TURNS, more=''), words), 'judge', 1, JUDGE_TURNS, JUDGE_TOKENS, min(until, time.monotonic() + JUDGE_S), LOOK, 'That was the last check. Give the JSON object now.'); return dict(verdict(st.messages[-1].get('content') if why == 'answered' else '', [i for i, _ in R], cost['calls']), stopped=why, cost=cost)
    finally: done(J, out)
def glm(out, store, words, R, until):
    m = tb.Machine('nl', out / 'work', tb.agent(out / 'work/agent')); load(m, store); M = [dict(role='system', content=JUDGE.format(turns=JUDGE_TURNS, more=BACK)), dict(role='user', content=words)]; until = min(until, time.monotonic() + JUDGE_S); t0 = time.monotonic(); use, calls, text, why = [], 0, '', ''
    T = [t for t in joined.TOOLS if t['function']['name'] in LOOK]; key = Path(os.environ['GLM_KEY_FILE']).read_text().strip()
    try:
        while True:
            left = until - time.monotonic()
            if left < 1: why = 'time'; break
            body = dict(model=seat.MODEL, messages=M, max_tokens=3000, temperature=0.6, reasoning_effort='low', **(dict(tools=T) if calls < JUDGE_TURNS else {}))
            # curl, for one limit on the whole answer
            p = subprocess.run(['curl', '-sS', '--max-time', f'{left:.1f}', '-H', 'Content-Type: application/json', '-H', '@-', '--data-binary', '@' + str(ask_file(out, body)), seat.URL], input=f'Authorization: Bearer {key}\n', capture_output=True, text=True)
            if p.returncode == 28: why = 'time'; break
            try: r = json.loads(p.stdout); x = r['choices'][0]['message']
            except Exception: why = f'GLM does not answer: {p.returncode} {p.stdout[:200]}'; break
            use.append(dict(r['usage'], model=r.get('model'))); M.append({k: v for k, v in x.items() if v is not None}); print(time.strftime('%T'), 'glm', round(time.monotonic() - t0, 1), [c['function']['arguments'][:80] for c in x.get('tool_calls') or []], file=sys.stderr, flush=True)
            if not x.get('tool_calls'): text, why = x.get('content') or '', 'answered'; break
            calls += 1; n = sum(m_['role'] == 'tool' for m_ in M)
            for i, c in enumerate(x['tool_calls']):
                try: a = json.loads(c['function']['arguments'] or '{}')
                except ValueError: a = {}
                M.append(dict(role='tool', tool_call_id=c['id'], content=(f'(c{n + i + 1}) ' + m.ask(dict(name=c['function']['name'], args=a, tasks=[], limit=max(1, int(until - time.monotonic()))))['result'])[:4000]))
    finally: m.down(); clean(out / 'work'); (out / 'glm.json').write_text(json.dumps(dict(messages=M, usage=use), indent=1)); (out / 'ask.json').unlink(missing_ok=True)
    n = sum(m_['role'] == 'tool' for m_ in M); v = verdict(text, [i for i, _ in R], n); return dict(v, stopped=why, cost=dict(seconds=round(time.monotonic() - t0, 1), written=sum(u['completion_tokens'] for u in use), read=sum(u['prompt_tokens'] for u in use), turns=len(use), calls=calls), model=use[0]['model'] if use else None)
def ask_file(out, body): p = out / 'ask.json'; p.write_text(json.dumps(body)); return p
def feedback(v, R):
    D = dict(R); E = [f'{e}, your call {json.dumps(D[int(e[1:])]["args"], ensure_ascii=False)[:300]}' if e[0] == 'r' else "the reviewer's own look at the folder" for e in v['evidence']]; return f'A reviewer looked at the result before it is submitted. Verdict: reject. Not met: {v["unmet"]} Shown by: {"; ".join(dict.fromkeys(E))}. If this is so, correct it, then submit. If it is not, submit as it is.'
def one(out, name, model):
    j = job(name); out.mkdir(parents=True); J = tb.Joined(model, out / 'base/work', tb.Journal(out / 'base/receipts'), 'nl'); setup(J.m, j['setup']); before = look(J.m.real('/testbed')); old = times(J.m.real('/testbed')); st = J.start(tb.system(J.m), j['ask']); J.s.tokens('ready'); row = dict(task=name, kind=j['kind'], known=j['known'], seed=1, accesses_kept=times(J.m.real('/testbed')) == old); t0 = time.monotonic()
    if j['known']:
        S = OLD / name / 'receipts'; B = lambda h: json.loads((S / 'blobs' / h).read_text()); D = []; J.until = t0 + 3600
        for r in map(json.loads, open(S / 'receipts.jsonl')):
            if r['kind'] != 'turn': continue
            did = B(r['did_blob']); st, _ = J.act(st, r['state'], B(r['message_blob']), end=r['end'], cost=r['cost']); D += [[a['result'][:300], b['result'][:300]] for a, b in zip(did, st.did) if joined.plain(a['result']) != joined.plain(b['result'])]
        o = json.loads((OLD / name / 'row.json').read_text()); row.update(end=st.end, seconds=o['seconds'], turns=o['turns'], written=o['written'], read=o['read'], differs=D)
    else:
        end, C = '', []
        J.until = t0 + LIMIT
        while not end:
            if time.monotonic() >= J.until: end = 'deadline'; break
            try: st = J.turn(st, f'b0:{len(C) + 1}', 1, deadline=J.until)
            except tb.Full as e: end = f'memory full: {e}'; break
            C.append(st.cost); end = st.end; print(time.strftime('%T'), name, st.name, round(time.monotonic() - t0), st.cost['prompt'], st.cost['written'], st.end, [(c['name'], not tb.solve.bad(c)) for c in st.did], file=sys.stderr, flush=True)
        row.update(end=end, seconds=round(time.monotonic() - t0, 1), turns=len(C), written=sum(c['written'] for c in C), read=sum(c['read'] for c in C))
    answer = (st.messages[-1].get('content') or '') if row['end'] == 'answered' else ''; after = look(J.m.real('/testbed')); wrong = j['right'](before, after, answer); row.update(answer=answer, right=row['end'] == 'answered' and not wrong, wrong=wrong, arms={}); store = out / 'store'; save(J.m, store); done(J, out / 'base'); keep = lambda: (out / 'row.json').write_text(json.dumps(row, indent=1, ensure_ascii=False)); keep(); print(time.strftime('%T'), name, 'FIRST ANSWER', row['end'], row['seconds'], 'right' if row['right'] else wrong, file=sys.stderr, flush=True)
    if row['end'] != 'answered': row['missing'] = 'he gave no answer'; keep(); clean(out); shutil.rmtree(store); return row
    R = list(enumerate([c for s in st.line() for c in s.did], 1)); words = evidence(j['ask'], R, answer)
    def window(label, words, spent, to=None):
        """One chance to correct. What is there at its end is handed in; without a new answer the first one stands."""
        o = out / label; left = LIMIT - row['seconds'] - spent
        if left < 5: return dict(missing='no time left of the 300 s')
        K = arm(model, o, store)
        try:
            n = carry(K, to or st, arm=label)
            if to:
                note = tb.left(n.memory.now, to.memory, K.m.cwd) + '\n' + words; M = list(n.messages); M[-1] = dict(M[-1], _note=note); n.memory.journal[-1] = dict(n.memory.journal[-1], _note=note); n = replace(n, messages=tuple(M), end='', head=K.j.add('rewind', n.head, at=to.name, note_blob=K.j.blob(note), machine='stays'))
            else: n = say(K, n, words)
            K.s.tokens('ready'); n, why, cost = turns(K, n, label, 1, WINDOW_TURNS, WINDOW_TOKENS, time.monotonic() + min(WINDOW_S, left), last='That was the last call. Submit now.'); new = (n.messages[-1].get('content') or '') if why == 'answered' else ''; a = look(K.m.real('/testbed')); said = new or answer; w = j['right'](before, a, said); either = j['right'](before, a, answer + '\n' + new); k = lambda x: {p: (v[0], v[1], v[3]) for p, v in x.items()}
            return dict(right=not w, wrong=w, right_with_first_answer=not either, answer=new, stopped=why, changed=k(a) != k(after), cost=cost, at=to and to.name)
        finally: done(K, o)
    def tried(label, f):
        if label not in ARMS: return {}
        try: row['arms'][label] = f()
        except Exception as e: traceback.print_exc(); row['arms'][label] = dict(missing=f'broken: {e!r}'[:300])
        x = row['arms'][label]; print(time.strftime('%T'), name, label, x.get('verdict', ''), x.get('unmet', ''), {True: 'right', False: x.get('wrong')}.get(x.get('right')), x.get('missing', ''), file=sys.stderr, flush=True); keep(); return x
    tried('A', lambda: window('A', CHECK, 0))
    for label, judge in (('B', lambda u: bonsai(model, out / 'B-judge', store, words, R, u)), ('C', lambda u: again(name) if VERDICTS else glm(out / 'C-judge', store, words, R, u))):
        def whole():
            left = LIMIT - row['seconds']
            if left < 5: return dict(missing='no time left of the 300 s')
            v = judge(time.monotonic() + left); x = dict(v, judge=v.pop('cost'))
            if v['verdict'] == 'reject': x.update(window(label, feedback(v, R), x['judge']['seconds']), corrected=True)
            else: x.update(right=row['right'], wrong=row['wrong'], corrected=False)
            return x
        (out / f'{label}-judge').mkdir(); x = tried(label, whole)
    to = re.fullmatch(r'r(\d+)\b.*', str(x.get('rewind_before') or ''), re.S)
    if x.get('corrected') and to and int(to[1]) in dict(R):
        n = 0
        for s in st.line():
            if n + len(s.did) >= int(to[1]): break
            n += len(s.did)
        tried('CR', lambda: window('CR', feedback(x, [r for r in R]), x['judge']['seconds'], s.parent))
    shutil.rmtree(store); return row
def check():
    bad = n = 0
    with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
        m = tb.Machine('nl', d, tb.agent(Path(d) / 'agent'))
        for name, j in jobs.J.items():
            for want, c in [(True, j['ref']), (False, 'true')] + [(False, b) for b in j['bad']]:
                m.sh('find /testbed -mindepth 1 -delete'); setup(m, j['setup']); b = look(m.real('/testbed')); _, said = m.sh('cd /testbed; ' + c); w = j['right'](b, look(m.real('/testbed')), said); n += 1
                if (not w) != want: bad += 1; print('BAD', name, c[:90], w, said[:200])
        m.down(); clean(d)
    print(n, 'checked,', bad, 'bad')
def same():
    """Copies of all set-up folders: content, modes, both times."""
    bad = 0; m = []
    with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
        d = Path(d); m = [tb.Machine('nl', d / x, tb.agent(d / x / 'agent')) for x in 'ab']; names = [*jobs.J, *jobs.KNOWN]
        for n in names:
            m[0].sh('find /testbed -mindepth 1 -delete'); setup(m[0], job(n)['setup']); r = m[0].real('/testbed'); t = times(r); save(m[0], d / 's' / n); manifest('/testbed', m[0].real); load(m[1], d / 's' / n); q = m[1].real('/testbed'); ok = times(r) == t == times(q) and look(r) == look(q)
            if not ok: bad += 1; print('BAD', n, times(r) == t, t == times(q), look(r) == look(q))
        [x.down() for x in m]; [clean(d / x) for x in 'ab']; clean(d / 's')
    print(len(names), 'copied,', bad, 'bad')
if __name__ == '__main__':
    if sys.argv[1] == '--check': check()
    elif sys.argv[1] == '--copy': same()
    else:
        out, model = Path(sys.argv[1]), None; out.mkdir(parents=True, exist_ok=True)
        for n in sys.argv[2:]:
            if (out / n).exists(): continue
            try: model = model or tb.live.Socrates(os.environ['SOCRATES']); r = one(out / n, n, model)
            except Exception as e: traceback.print_exc(); model = None; r = dict(task=n, end='broken', missing=repr(e)[:300])
            with open(out / 'rows.jsonl', 'a') as f: f.write(json.dumps(r, ensure_ascii=False) + '\n')
