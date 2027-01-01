"""recover.py: which strategy after which failure, facts that outlive a rejected branch, compaction, and the loop. All strategies are in registry.json; how a job is run is in live.py.
What the runtime knows: a check per part that says passes or does not, as a test suite would. Every policy has the same checks. Bonsai is told at most that a part did not pass, never what is right."""
import json, random
from dataclasses import replace
from pathlib import Path
from live import CLOSE, State, Ledger
HERE = Path(__file__).resolve().parent; REGISTRY = json.loads((HERE / 'registry.json').read_text()); S = REGISTRY['strategies']
def place(st, name):
    """(turn, word) a strategy goes back to, or why it cannot be used here."""
    k = st.failure['turn']; where = S[name]['place']
    if name == 'R5' and st.failure['kind'] != 'unread input': return None, 'no input was written over'
    if where == 'task': return (0, 0), ''
    if where == 'turn': return (k, 0), ''
    if where == 'clean':
        n = max((i + 1 for i in range(k) if sum(st.turns[i].passed) > (sum(st.turns[i - 1].passed) if i else 0)), default=0)
        return (None, 'the same place as R0') if n == 0 else ((n, 0), '') if n < k else (None, 'the failed turn is the first of this part')
    t = st.turns[k]; own = st.tokens[t.start:t.end]
    if CLOSE not in own or own.index(CLOSE) < 8: return None, 'no thought to go back into'
    return (k, own.index(CLOSE) // 2), ''
class Facts:
    """What was seen in branches that were given up: which commands ran for a part, and what its file held when it did not pass. Observed, with the receipt it comes from; never a diagnosis."""
    def __init__(self): self.all = []
    def see(self, job, st):
        f = st.failure; t = st.turns[f['turn']]; i = f['part']; got = t.after.content().get(f['file']) if f['file'] else None
        x = dict(absent=f.get('absent', []), part=i, file=f['file'], kind=f['kind'], commands=[c['args'].get('command', '') for c in t.commands if c['args']], got=None if got is None else (got.decode(errors='replace') if isinstance(got, bytes) else got)[:400], receipt=st.head)
        if not any(all(x[k] == y[k] for k in ('part', 'commands', 'got')) for y in self.all): self.all.append(dict(x, id=len(self.all)))
        return x
    def about(self, i): return [x for x in self.all if x['part'] == i]
    def text(self, i):
        L = []
        for x in self.about(i)[-3:]:
            c = '; '.join(x['commands'])[:400]
            if x['kind'] == 'repeats': L.append(f"This was run again and again and always gave the same answer: {c}")
            elif x['kind'] == 'never written': L.append(f"{x['file']} was not written.")
            elif x['kind'] in ('unread input', 'input changed'): L.append(f"This command changed {x['file']}, which was given and must stay as it is: {c}")
            else: L.append(f"This command was run: {c}\nAfter it {x['file']} held:\n{(x['got'] or '').rstrip() or '(nothing)'}\nThat did not pass the check.")
        gone = sorted({a for x in self.about(i) for a in x['absent']})
        if gone: L.append(f"Not installed here: {', '.join(gone)}.")
        return 'Note from the runtime. Earlier tries at the next step were undone.\n' + '\n'.join(L) + '\nDo it in another way.'
def runner_file(job, st): return job.out[st.failure['part']]
def restore(runner, job, st, name, facts):
    s = S[name]; (k, w), _ = place(st, name); note = None
    if s['inject'] == 'facts': note = facts.text(st.failure['part'])
    if s['inject'] == 'plan': note = f"Note from the runtime. An earlier try at the file {st.failure['file'] or runner_file(job, st)} was undone. {REGISTRY['plan']['text']}"
    b, start = runner.back(st, k, w, note); at = st.turns[k - 1].receipt if k else st.root   # the receipt of the turn before: the branch hangs there, not at the end of the failed run
    files = {n: runner.j.blob(d if isinstance(d, str) else d.decode(errors='replace')) for n, d in b.world.content().items()}
    return replace(b, head=runner.j.add('rewind', at, strategy=name, registry=REGISTRY['version'], choice=s['choice'], guard=s.get('guard', False), left=st.head, failure=st.failure, turn=k, word=w, tokens=len(b.tokens), tokens_blob=runner.j.blob(list(b.tokens)), note_blob=runner.j.blob(note) if note else None, facts=[x['id'] for x in facts.about(st.failure['part'])] if s['inject'] == 'facts' else [], files=files)), start
def branch(runner, job, st, name, seed, ledger, facts, until=None):
    b, start = restore(runner, job, st, name, facts); s = S[name]
    return runner.go(job, b, start, seed, s['choice'], ledger, guard=s.get('guard', False), until=until, name=name)
def choose(policy, st, tried, facts, rng):
    """The next strategy. tried: [(part, name, what the file held)]. Policies: retry, random, fixed:NAME, ranked, rules."""
    ok = [n for n in S if place(st, n)[0]]; f = st.failure; kind = 'missing tool' if f.get('absent') else f['kind']
    if policy == 'retry': return 'R0', 'always'
    if policy.startswith('fixed:'): n = policy[6:]; return (n, 'always') if n in ok else ('R0', f'{n}: {place(st, n)[1]}')
    if policy == 'random': return rng.choice(ok), f'one of {len(ok)}'
    order = [n for n in REGISTRY['ranked'].get(kind, REGISTRY['ranked']['unknown']) if n in ok]; used = [n for p, n, _ in tried if p == f['part']]
    if policy == 'rules':
        got = [g for p, _, g in tried if p == f['part']]
        if len(got) >= 2 and got[-1] is not None and got[-1] == got[-2]: order = sorted(order, key=lambda n: n not in ('R7', 'R6', 'R4'))   # the same wrong file twice: Bonsai means it, so change what he is told
    fresh = [n for n in order if n not in used]; return (fresh[0], f"{kind}, not tried for this part") if fresh else (order[len(used) % len(order)], 'all tried once')
def solve(runner, job, prompt, policy, seed, ledger, facts=None, compact=None, about=None, first=None):
    """A job to its end under one account. Returns (last state, history). first: the state of a stock run at its first certain failure, whose cost is in the ledger already; it is the same for every policy."""
    facts, H, tried, rng = facts or Facts(), [], [], random.Random(f'{seed} {policy}'); stock = REGISTRY['stock']
    if first is None or (policy == 'none' and first.failure): st = runner.begin(job, prompt, policy=policy, seed=seed, registry=REGISTRY['version'], **(about or {})); cur = runner.go(job, st, len(st.tokens), seed, stock, ledger, stop=policy != 'none')
    else: cur = replace(first, head=runner.j.add('policy', first.head, policy=policy, seed=seed, registry=REGISTRY['version']))
    while policy != 'none' and not (cur.end == 'answered' and not cur.failure) and ledger.left() and len(H) < 60:
        if cur.failure is None: break
        if compact and cur.end == 'context' and (c := compact(runner, job, cur)): H.append(dict(compacted=True)); cur = runner.go(job, c, len(c.tokens), seed * 1000 + len(H), stock, ledger); continue
        facts.see(job, cur); name, why = choose(policy, cur, tried, facts, rng); f = cur.failure; cost = ledger.used()[0]
        new = branch(runner, job, cur, name, seed * 1000 + len(H) + 1, ledger, facts)
        got = new.failure and facts.see(job, new)['got']; tried.append((f['part'], name, got if new.failure and new.failure['part'] == f['part'] else None))
        H.append(dict(strategy=name, why=why, kind=f['kind'], absent=f.get('absent', []), part=f['part'], turn=f['turn'], helped=bool(new.turns and new.turns[-1].passed[f['part']]), end=new.end, then=new.failure, cost=round(ledger.used()[0] - cost)))
        runner.j.add('choice', new.head, choice=H[-1])
        if new.failure is None or sum(new.turns[-1].passed) >= sum(cur.turns[-1].passed): cur = new   # a branch that lost parts is given up
    return cur, H
def compaction(first):
    """Compaction as request, check, commit. first: tokens of a first prompt for a request text. The new generation holds the request, what passed, and what is open; the old state stays."""
    def compact(runner, job, st):
        t = st.turns[-1]; keep = [i for i, p in enumerate(t.passed) if p]; left = [i for i, p in enumerate(t.passed) if not p]
        why = 'an input is not what it was' if any(t.after.content().get(n) != d for n, d in job.fixed.items()) else 'nothing passed yet' if not keep else 'nothing left' if not left else ''
        body = dict(kept=keep, open=left, read=sorted(t.read), refused=why)
        if why: runner.j.add('compaction refused', st.head, **body); return None
        w = st.turns[st.failure['turn']].before if st.failure and st.failure['kind'] == 'wrong output' else t.after
        if not all(job.passed(w)[i] for i in keep): w = t.after
        text = job.job['request'] + '\n\nNote from the runtime. This work was begun before. Done and checked, do not do these again:\n' + '\n'.join(f"- {job.parts[i]['text']}" for i in keep) + '\nStill to do:\n' + '\n'.join(f"- {job.parts[i]['text']}" for i in left)
        ids = first(text); assert len(ids) < len(st.tokens), 'a compaction that makes it longer'
        h = runner.j.add('compaction', st.head, **body, before=len(st.tokens), after=len(ids)); return State(tuple(ids), (), w, head=h, read=t.read, root=h)
    return compact
