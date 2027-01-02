"""contract.py: how a run goes on and ends. He acts with a tool, or hands in with done(result), or (arm DE) asks for another way with error(reason). Words without a tool are not an end. The runtime goes back and decides; the machine only goes forward.

One turn may hold several calls. They run in the order written. done or error counts only as the last of them. If anything follows it, or if it does not fit its schema, or if it is there twice, the whole turn is refused before anything of it runs.
What he drew and what was thrown away stays on the account: seconds, tokens, turns, calls."""
import copy, json, os, sys, time
from dataclasses import dataclass, field, replace
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / 'tb2')]
import tb
from tb import joined
tool = lambda name, words, arg, said: dict(type='function', function=dict(name=name, description=words, parameters=dict(type='object', properties={arg: dict(type='string', description=said)}, required=[arg])))
DONE = tool('done', 'Hands in the result and ends the work.', 'result', 'the final response, complete')
ERROR = tool('error', 'Says that the current approach is blocked. The runtime then lets you try another way. It does not end the work.', 'reason', 'what blocks it, concretely')
OLD = '- Stop when everything is done and checked, and reply with the full answer.'
NEW = '- Use tools to act or inspect. When the requested result is ready, call done with the final response.{error} Do not output a final answer as plain text.'
def system(text, error=False): assert text.count(OLD) == 1; return text.replace(OLD, NEW.format(error=' If the current approach is blocked, call error with a concrete reason.' if error else ''))
ACT = 'Note from the runtime: the last attempts from this point were dropped, as they went on without calling a tool. Nothing was run. Call one tool now, or done if the result is ready.'
UNSENT = 'Note from the runtime: the last reply from this point was dropped. It called no tool, so nothing was handed in. Call done with the final response, or another tool if something is still to do.'
class Watch:
    """Between the runner and Socrates: W1. A turn that has written `limit` tokens and has not begun a call is stopped there, while it is written."""
    def __init__(self, s, limit=None): self.s, self.limit, self.at = s, limit, 0
    def __getattr__(self, n): return getattr(self.s, n)
    def ask(self, line):
        if not line.startswith('run ') or not self.limit: self.at = 0 if line.startswith('load ') else self.at; return self.s.ask(line)
        v = self.s.ask(f'run {max(1, min(int(line[4:]), self.limit - self.at))}' if self.at < self.limit else line); self.at = len(v['words'])
        if v['stopped'] == 'limit' and self.at >= self.limit and '<tool_call>' not in v['written']: v['stopped'] = 'actionless'
        return v
class Contract(tb.Joined):
    """The same turns, with done and error read before anything runs."""
    def act(self, st, name, message, known=None, guard=False, **more):
        C = message.get('tool_calls') or []; names = [c['function']['name'] for c in C]; last = None
        if {'done', 'error'} & set(names):
            a = json.loads(C[-1]['function']['arguments'] or '{}'); arg = dict(done='result', error='reason').get(names[-1])
            if arg is None or sum(n in ('done', 'error') for n in names) > 1 or names[-1] not in self.ends or set(a) != {arg} or not isinstance(a[arg], str): return replace(st, name=name, parent=st, did=(), end='refused', written=more.get('written', ''), cost=more.get('cost'), head=self.j.add('refused', st.head, state=name, message_blob=self.j.blob(message), cost=more.get('cost'))), []
            last = (names[-1], a[arg]); more['end'] = last[0]; self.said = last[1]
        new, _ = super().act(st, name, dict(message, tool_calls=C[:-1]) if last else message, **more) if not last or C[:-1] else (super().act(st, name, {k: v for k, v in message.items() if k != 'tool_calls'}, **more))
        return (replace(new, head=self.j.add(last[0], new.head, said_blob=self.j.blob(last[1]))), []) if last else (new, [])
def told(J, st, note):
    """The same state with a note of the runtime behind its last message."""
    add = lambda m: dict(m, content=(m.get('content') or '') + '\n\n' + note); m = copy.deepcopy(st.memory); m.journal[-1] = add(m.journal[-1]); return replace(st, messages=st.messages[:-1] + (add(st.messages[-1]),), memory=m, head=J.j.add('note', st.head, note_blob=J.j.blob(note)))
BARE, FAULTS = 2, 2   # new tries for a whole task: for words without a tool; for calls that cannot be read, or that are refused
def go(J, st, seed, limit, protocol, w1=None, say=lambda *a: None, before=None, tell=False):
    """From a state to an end. before(st, k, left) may take him elsewhere between turns: (state, seed) or None. Returns a dict: end, state, answer, costs, dropped, events, saved."""
    t0 = time.monotonic(); J.until = t0 + limit; s = J.s; J.s = Watch(s, w1); costs, dropped, events, saved = [], [], [], []; n = bare = faults = idle = k = 0; sd = seed; end, answer = '', ''
    try:
        while not end:
            if time.monotonic() >= J.until: end = 'deadline'; break
            if before and (x := before(st, k, J.until - time.monotonic())): st, sd = x
            k += 1
            try: new = J.turn(st, f'b{n}:{k}', sd, deadline=J.until)
            except tb.Full as e: end = f'memory full: {e}'; break
            costs.append(new.cost); what = new.end; say(new, round(time.monotonic() - t0))
            if what in ('deadline', 'done', 'error') or not what: pass
            elif not protocol: end, st = what, new; break
            if what == 'deadline': end = what; break
            if not what: st, idle = new, 0; continue
            if what == 'done': end, answer, st = 'done', J.said, new; break
            if what == 'error': end, st = 'error', new; break   # arm DE has its own way on
            if what == 'answered': bare += 1; saved.append(new.messages[-1].get('content') or ''); stop = bare > BARE
            elif what == 'actionless': idle += 1; stop = idle > 2
            else: faults += 1; stop = faults > FAULTS
            dropped.append(dict(turn=new.name, why=what, written=new.cost['written'], seconds=round(new.cost['before'] + new.cost['write'], 2)))
            if stop: end = {'answered': 'protocol'}.get(what, what); break
            n += 1; sd = seed * 1000 + n; events.append(dict(turn=new.name, why=what, second=round(time.monotonic() - t0, 1), seed=sd)); st = replace(st, head=J.j.add('again', st.head, why=what, dropped=new.head, seed=sd, machine='stays'))
            if what == 'actionless' and idle == 2: st = told(J, st, ACT)
            if what == 'answered' and tell and bare == 1: st = told(J, st, UNSENT)   # arm DN; it stays there for the second try
    finally: J.s = s
    if end == 'answered': answer = st.messages[-1].get('content') or ''
    return dict(end=end, state=st, answer=answer, costs=costs, dropped=dropped, events=events, saved=saved, seconds=round(time.monotonic() - t0, 1))
