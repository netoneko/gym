"""run.py OUT LOAD FAMILY STATE CONTEXT SEED [list]: one LOCA-bench task with Bonsai in Socrates and our own loop ("Gym-adapted LOCA-bench"). The task, its tools and the judge are upstream's, in box.sh without a network; raw history, no compaction, no recovery, no guard.
Environment: LOCA; SOCRATES, a command with {ctx}; SOCRATES_PUT, a command that takes the run file."""
import json, os, re, select, subprocess, sys, time
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / 'recovery'))
DEADLINE, TURNS, LIMITS, CHUNK = 600, 50, dict(turn=4096, thought=1024), 192
RULES = '\n\nYou have at most {} tool calls and {} minutes. After each tool call you are told what is left. Work on your own, nobody will answer questions. When everything is done, call claim_done_claim_done.'
DESCRIBE = dict(type='function', function=dict(name='describe_tool', description='Gives the full definition of tools from the list: what they do and which parameters they take.', parameters=dict(type='object', properties=dict(names=dict(type='string', description='One or more tool names from the list, separated by commas')), required=['names'])))
LIST = '\n\nBesides describe_tool there are the tools in this list. Only the name and a short description are given here; describe_tool gives the full definition of one or more of them. Tools from the list are called in the same way as any other function.\n\n<tool_list>\n{}\n</tool_list>'
def line(t):
    """A tool in one line: its name and the first sentence of its description, without the server's name, which the tool's name begins with."""
    d = re.sub(r'^\[[^\]]*\]\s*', '', (t['function'].get('description') or '').strip()); return f"{t['function']['name']}: {re.split(r'(?<=[.!?])\s|\n', d)[0].strip()}"
def trimmed(text, tools):
    """The same prompt with describe_tool as the only full definition, and a line for each of the others."""
    a, z = text.index('<tools>\n') + 8, text.index('\n</tools>'); assert len(text[a:z].split('\n')) == len(tools); return text[:a] + json.dumps(DESCRIBE, ensure_ascii=False) + '\n</tools>' + LIST.format('\n'.join(map(line, tools))) + text[z + 9:]
def describe(tools, args):
    D = {t['function']['name']: json.dumps(t, ensure_ascii=False) for t in tools}; N = [n for n in re.split(r'[\s,;"\'\[\]]+', str(args.get('names', ''))) if n]; return '\n'.join(D.get(n, f'There is no tool named {n} in the list.') for n in N) or 'Give the names of one or more tools from the list.'
def left(turns, seconds): return f'[{turns} tool calls and {max(0, int(seconds // 60))} minutes left]'
class Box:
    def __init__(self, out, *task):
        self.log = open(out / 'box.log', 'w'); st = Path(os.environ['LOCA']) / 'states' / '-'.join(map(str, task)); st.mkdir(parents=True, exist_ok=True); assert os.environ.get('SAVE') or (st / 't').exists(), 'this task has not been built yet: check.py'; self.p = subprocess.Popen([H / 'box.sh', out / 'box', st, 'python', H / 'task.py', *map(str, task)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log); self.b = b''
    def ask(self, q, seconds):
        """One line for one line; None if it takes longer."""
        if q is not None: self.p.stdin.write(json.dumps(q).encode() + b'\n'); self.p.stdin.flush()
        end = time.monotonic() + seconds
        while b'\n' not in self.b:
            if not select.select([self.p.stdout], [], [], max(0, end - time.monotonic()))[0]: return None
            x = os.read(self.p.stdout.fileno(), 1 << 20)
            if not x: raise RuntimeError('the box is gone')
            self.b += x
        line, self.b = self.b.split(b'\n', 1); return json.loads(line)
    def close(self): self.p.kill(); self.p.wait(); self.log.close()
def prompt(given):
    """The text of the first prompt, as the model's own template in llama-server made it for this family's tools: the request and our rules put in."""
    p = json.loads((H / 'prompts' / f"{given['family']}.json").read_text()); assert p['tools'] == given['tools'], 'not the tools that the prompt was made for'; assert p['text'].count('\0') == 1
    return p['text'].replace('\0', given['prompt'].strip() + RULES.format(TURNS, DEADLINE // 60))
def main(out, load, family, state, ctx, seed, short=False):
    import live; from receipts import Journal
    out = Path(out).resolve(); (out / 'box').mkdir(parents=True); J = Journal(out / 'receipts'); box = Box(out, load, family, state); given = box.ask(None, 240)
    if not given or 'failed' in given: box.close(); raise SystemExit(f'the task could not be built: {given}')
    s = live.Socrates(os.environ['SOCRATES'].replace('{ctx}', str(ctx))); text = prompt(given); text = trimmed(text, given['tools']) if short else text; ids = s.tokens(text); name = f'loca-{os.getpid()}'
    run = dict(schema=1, case=f'{family}-{state}', intent='loca', names='bash', split='loca', seed=seed, first=None, grade={}, tools=[DESCRIBE] * short + given['tools'], limits=LIMITS, turns=[dict(prompt_ids=ids, output_ids=[], before=dict(tasks=[], page=[]), events=[])]); (out / 'run.json').write_text(json.dumps(run))
    with open(out / 'run.json') as h: subprocess.run(live.shlex.split(s.put.replace('{}', f'{name}.json')), stdin=h, check=True, timeout=60)
    head = J.add('root', None, load=load, family=family, state=state, context=ctx, seed=seed, tools='list' if short else 'full', prompt_blob=J.blob(text), prompt_tokens=len(ids), limits=LIMITS, deadline=DEADLINE, turns=TURNS)
    T, end, verdict, full = [], '', None, None; write = read = 0.; t0 = time.monotonic(); gone = lambda: time.monotonic() - t0
    try: s.ask(f'load {name} 0'); s.ask('seek 0'); [s.ask(x) for x in ('choice 0.7 0.8', f'seed {seed}')]; n0 = s.read
    except live.Refused as e:
        if 'context' not in str(e): raise
        end, full = 'does not fit', len(ids)
    first = round(gone(), 2); seen = 0
    while not end:
        a = time.monotonic()
        while True:
            rest = DEADLINE - gone()
            if rest <= 0: end = 'deadline'; break
            v = s.ask(f'run {CHUNK if rest > 12 else 24}')
            if v['stopped'] != 'limit': break
        w = time.monotonic() - a; write += w; words = len(v['words']); t = dict(n=len(T), written=v['written'], words=words - seen, context=len(ids) + words, write=round(w, 2), at=round(gone(), 1), in_thought=v['call_in_thought'], calls=[], answers=[]); seen = words; new = [c for c in v['calls'] if c['receipt'] is None]
        if not end:
            if gone() >= DEADLINE: end = 'deadline'
            elif v['stopped'] == 'answer': end = 'answered'
            elif v['stopped'] != 'action': end = v['stopped']
        if not end and v['action'] == 'malformed': end = 'malformed call'
        if not end:
            t['calls'] = [[c['op'], c['args']] for c in new]; own = {i: describe(given['tools'], x) for i, (n, x) in enumerate(t['calls']) if short and n == 'describe_tool'}; real = [c for i, c in enumerate(t['calls']) if i not in own]
            r = box.ask(dict(calls=real), DEADLINE - gone()) if real else dict(answers=[], verdict=None, seconds=0.)
            if r and r.get('answers') is not None: it = iter(r['answers']); r['answers'] = [own[i] if i in own else next(it) for i in range(len(t['calls']))]
            if r is None: end = 'deadline in a tool'
            elif 'failed' in r: end = 'tool system failed'; t['failed'] = r['failed']
            elif r['verdict']: end, verdict = 'claimed done', r['verdict']
            else:
                t['tool'] = r['seconds']; A = list(r['answers']); t['answers'] = A; note = left(TURNS - len(T) - 1, DEADLINE - gone())
                if len(T) + 1 >= TURNS: end = 'turns'
                else:
                    B = [*A[:-1], A[-1] + '\n' + note]; b = time.monotonic()
                    try: v = s.ask('answer ' + json.dumps(B)); t['read'] = round(time.monotonic() - b, 2); read += t['read']; t['answer_tokens'] = len(v['words']) - seen; seen = len(v['words']); t['context_after'] = len(ids) + seen
                    except live.Refused as e:
                        if 'context' not in str(e): raise
                        end = 'context'; full = len(ids) + seen + len(s.tokens('\n'.join(B)))
        head = J.add('turn', head, n=t['n'], written_blob=J.blob(t['written']), calls_blob=J.blob(t['calls']), answers_blob=J.blob(t['answers']), context=t['context'], at=t['at'], end=end, in_thought=t['in_thought']); T.append(t)
        if gone() >= DEADLINE and not end: end = 'deadline'
    seconds = round(gone(), 1); after = None
    if end == 'answered': r = box.ask(dict(judge=True), 120); verdict = r and r.get('verdict')
    elif not verdict and end != 'deadline in a tool': r = box.ask(dict(judge=True), 120); after = r and (r.get('verdict') or r)   # only for the record: a run that was cut off is not right
    box.close(); s.p.stdin.close(); s.p.wait(30)
    row = dict(tools='list' if short else 'full', load=load, family=family, state=state, context=ctx, seed=seed, end=end, right=bool(verdict and verdict['reward'] == 1 and seconds <= DEADLINE), verdict=verdict, left_behind=after, seconds=seconds, setup=given['seconds'], turns=len(T), prompt=len(ids), first_read=first, write=round(write, 1), read=round(read, 1), tool=round(sum(t.get('tool', 0) for t in T), 1), written=sum(t['words'] for t in T), answers=sum(t.get('answer_tokens', 0) for t in T), peak=max([len(ids), *(t.get('context_after', t['context']) for t in T)]), wanted=full, in_thought=sum(t['in_thought'] for t in T), receipt=head, machine=os.environ.get('MACHINE', '?'))
    (out / 'turns.json').write_text(json.dumps(T)); (out / 'row.json').write_text(json.dumps(row)); print(json.dumps({k: row[k] for k in ('load', 'family', 'context', 'end', 'right', 'seconds', 'turns', 'prompt', 'peak')}), flush=True)
if __name__ == '__main__': a = sys.argv[1:]; main(a[0], a[1], a[2], int(a[3]), int(a[4]), int(a[5]), a[6:] == ['list'])
