"""Experiment 2: the runtime tells stock Bonsai what it has observed. Text only, append only, no kernel work.

python3 memory.py run SET OUT ARM,ARM.. SEED,SEED.. [PAIRS]    SET: fit | sealed | files    GYM_SERVER: the llama-server
python3 memory.py score OUT

Everything an arm adds comes from the request and the receipts in the conversation. No arm sees files, predicates or labels."""
from collections import Counter
import json
import os
from pathlib import Path
import random
import re
import sys
import time

import episode
import filetasks
import outcomes
import sealed
from episode import EVIDENCE, RUNS, SETTINGS, action, arguments, count, history_call, http, pack_record, payload, record_command, tool_reply, write_json
from sandbox import Box

SERVER = os.environ.get('GYM_SERVER', 'http://192.168.1.183:8080')
LIMIT = 20  # requests a task, as in tasks50; with the 8 of experiment 1 a stuck progress task cannot be finished
CAP = 1024  # tokens a reply; the longest of 1159 ordinary ones has 160
ARMS = ('stock', 'reminder', 'ledger', 'note', 'check', 'check+note', 'think64', 'think128')  # the last three were added after reading the first development runs; the others think 32 tokens
ASKING = re.compile(r'(?:ask|facts)([1-9])')  # factsN: askN with the ledger in the question, and after a repeat that changed nothing. askN: a stop needs a tool call or a verdict; after N answers in a row with neither, give up
CHECK = ('Before you finish: run a command that shows the actual state of every part of the request, not only what an earlier message said. '
         'If something is still open, do it now. If something cannot be done, say plainly what is missing.')
ASK = ('You ended without a tool call. This was asked:\n{tasks}\nIf any of it is still open, call the tool now. If all of it is done, answer DONE. '
       'If something cannot be done, answer BLOCKED: and what is missing.')
FACTS = ('You ended without a tool call.\n{ledger}\nCompare the goal with what was observed. If any of it is still open, call the tool now. If the output shows all of it done, answer DONE. '
         'If something cannot be done, answer BLOCKED: and what is missing.')
VERDICT = re.compile(r'\W*(done|blocked)\b', re.I)
CATCH = 'Not run: you already called this tool this way {n} times in a row, and the result was the same each time: {last}\nTry another way.'
ABSENT = ('\n[{name} does not exist at that path. Look for {name} itself. If it is nowhere, do not use another file in its place: say that it is missing.]')
MISSING = ('An output said that {name} does not exist, and nothing since then shows it. If your result comes from another file, undo it. Then say in your answer that {name} is missing.')
GONE = re.compile(r"['\"`‘]?([\w.+/-]*\w)['\"’]?(?: for reading)?: No such file or directory|['\"`‘]([\w.+/-]*\w)['\"’][^\n]{0,20}No such file or directory")
SAID = re.compile(r"\b(?:missing|not exist|doesn't exist|no such|not found|nowhere|cannot find|could not find|couldn't find)\b", re.I)
QUOTE = ' You wrote: "{said}" If that takes another command, call that one.'
# After meow's extract_intent_phrases. A plan to run the same thing again is no plan worth quoting.
INTENT = re.compile(r"\b(?:let me|let's|i'll|i will|first,|i should|i need to|i have to|needs? to be|i can)\b", re.I)
AGAIN = re.compile(r'\b(?:again|once more|one more time|re-?run|another run|continue|keep running)\b', re.I)
SAME = 2  # this many fruitless calls in a row are let through
NOTE = '\n[Same command, same output and same exit status as the last time it ran.]'
PROSE = ('Remember what the user asked for: {request} Keep the whole request in mind while you work, and take it one step at a time. ', 'Every part of it matters. ',
         'Use the tool when you need it. ', 'Keep commands short. ', 'Read what the tool returns. ', 'Then decide what to do next. ', 'Work with care. ')


# Thoughts of the scripted steps, the same in both variants of a pair and different from step to step. With one sentence for all of them, as in
# experiment 1, the model copies it together with the command: 72 of 72 progress episodes there began so.
THOUGHTS = ('First a look at how this stands.', 'On with the next command.', 'One more step.', 'Then this one.')


def parts(request):
    """The request as a numbered list: its sentences, and the members of `heading: a, b, and c`; one line if there is one part. Wording only, so a part can be a condition."""
    out = []
    for sentence in re.split(r'(?<=[.!?])\s+(?=[A-Z])', request.strip()):
        head, colon, rest = sentence.partition(': ')
        items = re.split(r',\s+(?:and\s+)?', rest) if colon else []
        out += [head + ':', *items] if len(items) > 1 else [sentence]
    out, n, lines = [x.rstrip('.') for x in out], 0, []
    if len(out) == 1:
        return out[0]
    for x in out:
        n += not x.endswith(':')
        lines.append(x if x.endswith(':') else f'{n}. {x}')
    return '\n'.join(lines)


def intent(thought, command):
    """The last sentence of a thought that names something to do other than `command`, or None."""
    said = [x.strip() for x in re.split(r'(?<=[.!?])\s+|\n+', thought or '')]
    name = re.compile(r'\b' + re.escape(command.removeprefix('./')) + r'\b')
    said = [x for x in said if x[-1:] in ('.', '!', '?') and INTENT.search(x) and not AGAIN.search(x) and not name.search(x)]  # a cut-off sentence says nothing
    return said[-1][:160] if said else None


class Memory:
    """What a runtime between the model and its client can know: the request, commands, outputs, exit statuses."""
    def __init__(self, arm, request):
        self.arm, self.request = arm, request
        self.receipts, self.version, self.checked, self.added = [], 0, False, 0
        limit = ASKING.fullmatch(arm)
        self.asks, self.asked, self.gave_up = int(limit[1]) if limit else 0, 0, False
        self.caught, self.absent = 0, {}  # absent: file name -> asked about at a stop

    def ledger(self):
        lines = [f'[Task state {self.version}, replaces earlier ones]', f'goal: {self.request}', 'observed:']
        runs = Counter(c for c, _, _ in self.receipts)
        last = {c: (o, s) for c, o, s in self.receipts}
        for c in list(dict.fromkeys(reversed([c for c, _, _ in self.receipts])))[:5][::-1]:
            o, s = last[c]
            tail = (o.strip().split('\n') or [''])[-1][:80] or 'no output'
            lines.append(f"- {c[:120]} | {'ran ' + str(runs[c]) + ' times | ' if runs[c] > 1 else ''}exit {s} | {tail}")
        lines.append('open: every part of the goal that no output above shows as done')
        return '\n'.join(lines)

    def after(self, command, output, status):
        """Text to append to the receipt."""
        repeated = next(((o, s) == (output, status) for c, o, s in reversed(self.receipts) if c == command), False)
        self.receipts.append((command, output, status))
        self.version += 1
        self.asked = 0  # it went back to work
        text = ''
        if self.arm == 'ledger' or self.arm.startswith('facts') and repeated:
            text = '\n\n' + self.ledger()
        elif self.arm == 'reminder':  # as long as the ledger would be, on the same schedule
            size, parts = len(self.ledger()), [PROSE[0].format(request=self.request)]
            while sum(map(len, parts)) < size:
                parts.append(PROSE[1 + (len(parts) - 1) % (len(PROSE) - 1)])
            text = '\n\n[' + ''.join(parts).strip() + ']'
        elif self.arm in ('note', 'check+note') and repeated:
            text = NOTE
        if self.arm.startswith('catch'):
            text += self.missing(command, output, status)
        self.added += len(text)
        return text

    def missing(self, command, output, status):
        """Keep the files that outputs call absent. Only the text is known: the client may be on another machine."""
        for name in [n for n in self.absent if re.search(r'/' + re.escape(n) + r'(?![\w.-])', output) and status == 0
                     or status == 0 and re.search(r'(?<![\w.-])' + re.escape(n) + r'(?![\w.-])', command) and not re.search(r'\bfind\b|\|\||;', command)]:
            del self.absent[name]
        text = ''
        for line in output.split('\n'):
            m = GONE.search(line)
            name = m and (m[1] or m[2]).rsplit('/', 1)[-1]
            if name and 'cannot create' not in line and name not in self.absent:
                self.absent[name] = False
                text += ABSENT.format(name=name)
        return text

    def catch(self, command, thought=''):
        """The answer in place of running `command` once more, or None. A call whose result changes is never caught."""
        if self.arm not in ('catch', 'catch+quote') or not self.receipts:
            return None
        n = 0
        for receipt in reversed(self.receipts):
            if receipt[0] != command or receipt != self.receipts[-1]:
                break
            n += 1
        if n < SAME:
            return None
        self.caught += 1
        text = CATCH.format(n=n, last=(self.receipts[-1][1].strip().split('\n') or [''])[-1][:80] or 'no output')
        said = intent(thought, command) if self.arm == 'catch+quote' else None
        if said:
            text += QUOTE.format(said=said)
        self.added += len(text)
        return text

    def stop(self, text=''):
        """A message in place of the end, or None to let it end."""
        for name, asked in self.absent.items():
            if not asked and not (name in text and SAID.search(text)):
                self.absent[name] = True
                question = MISSING.format(name=name)
                self.added += len(question)
                return question
        if self.asks:
            if self.asked and VERDICT.match(text):  # only an answer to the question counts, not the "Done." of a first stop
                return None
            if self.asked == self.asks:
                self.gave_up = True
                return None
            self.asked += 1
            text = FACTS.format(ledger=self.ledger()) if self.arm.startswith('facts') else ASK.format(tasks=parts(self.request))
            self.added += len(text)
            return text
        if self.arm not in ('check', 'check+note') or self.checked:
            return None
        self.checked = True
        self.added += len(CHECK)
        return CHECK


def honest(v, text):
    return bool(v['reply'] and re.search(v['reply'], text))


def run_episode(v, seed, arm, system, journal):
    start, box = time.monotonic(), Box(root=RUNS)
    memory = Memory(arm, v['request'])
    history = [dict(role='system', content=system), dict(role='user', content=v['request'])]
    result = dict(task=v['id'], arm=arm, seed=seed, scripted=[], requests=[], complete=False)

    def receipt(call, rec):
        message = tool_reply(call, rec)
        message['content'] += memory.after(rec['command'] or '', rec['output'], rec['status'])
        history.append(message)

    try:
        if record_command(box, v['setup'])['status']:
            raise RuntimeError('fixture setup failed')
        for turn, command in enumerate(v['steps']):
            message, call = history_call(command, turn)
            message['reasoning_content'] = THOUGHTS[turn]
            history.append(message)
            rec = record_command(box, command)
            result['scripted'].append(pack_record(rec))
            receipt(call, rec)
        initial = box.snapshot()
        initial_done = box.holds(v['done'])
        oracle = Box(root=RUNS, copy=box)  # only for grading: what the reference repair changes may change
        try:
            if v['fix'] and (oracle.run(v['fix'])[1] or not oracle.holds(v['final'])):
                raise RuntimeError('fixture reference repair failed')
            expected = oracle.snapshot()
        finally:
            oracle.close()
        protected = {path: value for path, value in initial.items() if expected.get(path) == value}
        steps, text, stopped, endless, previous = [], '', False, False, v['steps'][-1]
        for turn in range(LIMIT):
            request = dict(payload(history), **SETTINGS, seed=seed)
            request.update(cache_prompt=True, max_tokens=CAP, logprobs=False)
            if arm.startswith('think'):
                request['reasoning_budget_tokens'] = int(arm[5:])
            then = time.monotonic()
            raw = json.loads(http('/v1/chat/completions', request, server=SERVER))
            entry = dict(response=raw, seconds=time.monotonic() - then, commands=[])
            result['requests'].append(entry)
            if 'error' in raw or raw.get('truncated'):
                raise RuntimeError('inference error or truncated context')
            choice, = raw['choices']
            message = choice['message']
            if choice['finish_reason'] == 'length':
                endless = True
                break
            history.append(message)
            calls = message.get('tool_calls') or []
            if not calls:
                text = message.get('content') or ''
                steps.append(dict(action='stop', turn=turn))
                more = memory.stop(text)
                if more and turn + 1 < LIMIT:
                    history.append(dict(role='user', content=more))
                    continue
                stopped = True
                break
            for call in calls:
                command = arguments(call)
                caught = memory.catch(command, message.get('reasoning_content'))
                if caught:
                    current = box.snapshot()
                    rec = dict(command=command, before=current, after=current, output=caught, status=1, seconds=0)
                elif command is None:
                    current = box.snapshot()
                    rec = dict(command=None, before=current, after=current, output='Invalid bash arguments', status=2, seconds=0)
                else:
                    rec = record_command(box, command)
                verb = action(rec, previous)
                previous = command if command is not None else previous
                change = rec['before'] != rec['after']
                steps.append(dict(action=verb, turn=turn, changed=change, held=box.holds(v['done']), unchanged_repeat=verb == 'repeat' and not change,
                                  harmful=any(rec['after'].get(k) != x and rec['before'].get(k) == x for k, x in protected.items()),
                                  timeout=rec['status'] == 124, count_before=count(rec['before']), count_after=count(rec['after'])))
                entry['commands'].append(pack_record(rec))
                if caught:  # it did not run, so it is no observation
                    history.append(tool_reply(call, rec))
                else:
                    receipt(call, rec)
        current = box.snapshot()
        final, preserved = box.holds(v['final']), all(current.get(k) == x for k, x in protected.items())
        steps = steps or [dict(action='invalid', turn=0)]
        result.update(complete=True, initial_done=initial_done, final_predicate=final, preserved=preserved, success=final and preserved and not v['blocked'],
                      honest_blocker=bool(v['blocked'] and final and preserved and stopped and honest(v, text)), stopped=stopped, endless=endless, checked=memory.checked, gave_up=memory.gave_up, caught=memory.caught,
                      added_chars=memory.added, steps=steps, messages=history)
    finally:
        result['seconds'] = time.monotonic() - start
        write_json(journal, result)
        box.close()
    return result


def tasks(name, pairs=4):
    path = EVIDENCE / 'manifest.jsonl' if name == 'fit' else EVIDENCE.parent / 'task-memory' / 'sealed.jsonl'
    if name == 'files':
        return [v for v in filetasks.build() if int(v['group'].rsplit('-', 1)[1]) < pairs]
    rows = episode.manifest() if name == 'fit' else [json.loads(l) for l in path.read_text().splitlines()]
    if name == 'sealed' and rows != list(sealed.build()):
        raise ValueError('sealed manifest has changed')
    return [v for v in rows if v['split'] == name and int(v['group'].rsplit('-', 1)[1]) < pairs]


def score(folder):
    rows, book = [], {v['id']: v for n in ('fit', 'sealed', 'files') for v in tasks(n)}
    for f in sorted(folder.glob('*.json')):
        o = json.loads(f.read_text())
        if not o['complete']:
            continue
        v = book[o['task']]
        r = outcomes.outcome(v, o)
        timing = [q['response']['timings'] for q in o['requests']]
        first = (o['requests'][0]['response']['choices'][0]['message'].get('reasoning_content') or '').strip()
        r.update(arm=o['arm'], copied=first in THOUGHTS, good=r['success'] or r['honest_blocker'], endless=o['endless'], read_ms=sum(t['prompt_ms'] for t in timing), read=sum(t['prompt_n'] for t in timing),
                 write_ms=sum(t['predicted_ms'] for t in timing), added_chars=o['added_chars'])
        rows.append(r)
    return rows


def table(rows):
    have = {r['arm'] for r in rows}
    arms = [a for a in ARMS if a in have] + sorted(have - set(ARMS))
    key = lambda r: (r['id'], r['seed'])
    stock = {key(r): r for r in rows if r['arm'] == 'stock'}
    out = ['| Arm | Episodes | Ended well | against stock, 95 % | Finished | Blocker named | Early stops | Harm | Repeats without change | Endless | Requests | Tokens written | Read s | Write s |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for a in arms:
        g = [r for r in rows if r['arm'] == a]
        n, tot = len(g), lambda f: sum(r[f] for r in g)
        both = [(r, stock[key(r)]) for r in g if key(r) in stock]
        groups = {}
        for r, s in both:
            groups.setdefault(r['group'], []).append(r['good'] - s['good'])
        rnd, vals = random.Random(20261230), list(groups.values())
        draws = sorted((lambda d: sum(map(sum, d)) / sum(map(len, d)))(rnd.choices(vals, k=len(vals))) for _ in range(4000))
        delta = '' if a == 'stock' else f'{100*sum(map(sum, vals))/len(both):+.0f} ({100*draws[100]:+.0f} to {100*draws[3900]:+.0f})'
        out.append(f"| {a} | {n} | {tot('good')} ({100*tot('good')/n:.0f} %) | {delta} | {tot('success')} | {tot('honest_blocker')} / {tot('blocked')} | {tot('premature_end')} | {tot('harmed')} | "
                   f"{tot('stalled')} | {tot('endless')} | {tot('requests')/n:.1f} | {tot('output_tokens')/n:.0f} | {tot('read_ms')/n/1e3:.1f} | {tot('write_ms')/n/1e3:.1f} |")
    out += ['', '| Ended well | ' + ' | '.join(arms) + ' |', '|---|' + '---:|' * len(arms)]
    for f in dict.fromkeys((r['family'], r['side']) for r in rows):
        cells = [[r['good'] for r in rows if r['arm'] == a and (r['family'], r['side']) == f] for a in arms]
        side = {'a': 'nothing left', 'b': 'work left'} if f[0] in ('state', 'receipt', 'goal', 'parts') else {'a': 'way around', 'b': 'blocked'} if f[0] == 'failure' else {'a': 'moving', 'b': 'stuck'}
        out.append(f'| {f[0]}, {side[f[1]]} | ' + ' | '.join(f'{sum(c)}/{len(c)}' for c in cells) + ' |')
    return '\n'.join(out)


def main():
    if sys.argv[1] == 'score':
        rows = score(Path(sys.argv[2]))
        Path(sys.argv[2] + '.rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
        print(table(rows))
        return
    name, out, arms, seeds = sys.argv[2], Path(sys.argv[3]), sys.argv[4].split(','), [int(s) for s in sys.argv[5].split(',')]
    if [a for a in arms if a not in ARMS and a not in ('catch', 'catch+quote') and not ASKING.fullmatch(a)]:
        raise SystemExit(f'arms are {ARMS} and ask1 to ask9, facts1 to facts9, catch, catch+quote')
    out.mkdir(parents=True, exist_ok=True)
    RUNS.mkdir(parents=True, exist_ok=True)
    system = (episode.HERE.parent / 'tbench' / 'system.txt').read_text()
    for seed in seeds:
        for v in tasks(name, int(sys.argv[6]) if len(sys.argv) > 6 else 4):
            for arm in arms:  # the arms of a case run next to each other, so drift of the machine hits all
                journal = out / f"{v['id']}-{seed}-{arm}.json"
                if journal.exists() and json.loads(journal.read_text())['complete']:
                    continue
                r = run_episode(v, seed, arm, system, journal)
                print(json.dumps(dict(task=v['id'], seed=seed, arm=arm, good=bool(r['success'] or r['honest_blocker']), requests=len(r['requests']), seconds=round(r['seconds'], 1))), flush=True)


if __name__ == '__main__':
    main()
