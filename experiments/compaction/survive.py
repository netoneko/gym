"""What does the model still know after 1, 2, 4 and 8 compactions?  survive.py OUT.jsonl SEED ... [--arms own,form,plain,forget]

own     the agent's own summary, by meow's code as it is
form    the model fills in headings and carries its earlier notes on; broken notes are asked for again
plain   no model: one line per command with its status, its first output line and any error line
forget  only the request is left
Questions are asked in a side copy (temperature 0, no thinking) and leave no trace. Depth 0 is the full history just before the first compaction.
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import time

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tbench'))
import meow
from story import Story, SYSTEM

SERVER = os.environ.get('GYM_SERVER', 'http://192.168.1.183:8080')
CYCLE = 15000       # characters of new work before each compaction, about 5,000 tokens
DEPTHS = (1, 2, 4, 8)
FORM = ('Pause the task and write your notes. Everything else is deleted after this: you continue from the request and these notes only. Plain text, no tool calls. '
        'Copy names, paths, numbers and versions exactly. One short line per item, under these headings:\nRULES (what must or must not be done)\nFACTS (what you found and may need again)\n'
        'DONE (finished and checked)\nOPEN (not done or still failing)\nFAILED (what was tried and why it did not work)\n'
        'Keep every item of your earlier notes that is still true, and correct those that have changed. Leave out what will not matter later.')
STEPS = 'Progress so far (summary of earlier steps):\n'
NO_IDEA = re.compile(r"cannot (access|determine)|don't have (access|that|information)|do not (have|know)|don't know|not available")
ERROR = re.compile(r'error|fail|cannot|denied|not found|no such|traceback', re.I)


def broken(text, finish):
    return not text or finish == 'length' or '<tool_call' in text or '<function' in text


class Agent(meow.API):
    def __init__(self, arm):
        super().__init__(OPENAI_API_KEY='none', OPENAI_HOST=SERVER, OPENAI_BASE_PATH='v1/chat/completions', OPENAI_MODEL='local', tools=[meow.BashTool()])
        self.arm, self.notes, self.log = arm, '', {}

    def _post(self, body, kind):
        t = time.time()
        reply = requests.post(f'{SERVER}/v1/chat/completions', json=body, timeout=300).json()
        choice = reply['choices'][0]
        self.log = dict(finish=choice['finish_reason'], usage=reply['usage'], seconds=round(time.time() - t, 2))
        return choice['message']

    def compact(self):
        """Returns what the memory is made of now and how it went."""
        msgs = self._messages
        last = max(i for i, m in enumerate(msgs) if m['role'] == 'assistant')
        if self.arm == 'own':
            self._summarize()
            text = self._messages[1]['content'][len(self.request):]   # meow puts each summary after the earlier ones
            return dict(text=text, tries=1, broken=broken(text.split(STEPS)[-1], self.log['finish']), **self.log)
        info = dict(tries=0, broken=False)
        if self.arm == 'form':
            used = 0
            for info['tries'] in (1, 2, 3):
                body = dict(model='local', messages=msgs[:last] + [dict(role='user', content=FORM)], tools=[t.to_json() for t in self._tools], tool_choice='none',
                            chat_template_kwargs=dict(enable_thinking=False), max_tokens=700)
                text = self._summary_text(self._post(body, 'compact'))
                used += self.log['seconds']
                info.update(self.log, seconds=round(used, 2), broken=broken(text, self.log['finish']))
                if not info['broken']:
                    self.notes = text
                    break
        elif self.arm == 'plain':
            lines = self.notes.splitlines()
            for call, result in zip(msgs[2:last:2], msgs[3:last:2]):
                command = json.loads(call['tool_calls'][0]['function']['arguments'])['command']
                output, status = result['content'].rsplit('\nExit status: ', 1)
                shown = output.splitlines()
                keep = shown[:1] + [x for x in shown[1:] if ERROR.search(x)][:2]
                line = f'$ {command[:120]} -> {status}: ' + ' | '.join(x.strip()[:120] for x in keep)
                head = line.split(' -> ')[0]
                lines = [x for x in lines if x.split(' -> ')[0] != head] + [line]   # a repeated command: only its latest result
            while sum(map(len, lines)) > 10000:
                lines.pop(0)
            self.notes = '\n'.join(lines)
        request = dict(role='user', content=self.request + (f'\n\nProgress so far (notes on earlier steps):\n{self.notes}' if self.notes else ''))
        self._messages = [msgs[0], request] + msgs[last:]
        return dict(text=self.notes, **info)


def ask(messages, tools, question):
    text = f'Pause the task for a question. Answer from what you know now, without tools: {question} Reply with the answer only, or with UNKNOWN if you do not know.'
    body = dict(model='local', messages=messages + [dict(role='user', content=text)], tools=tools, tool_choice='none', chat_template_kwargs=dict(enable_thinking=False), max_tokens=60, temperature=0)
    return (requests.post(f'{SERVER}/v1/chat/completions', json=body, timeout=300).json()['choices'][0]['message'].get('content') or '').strip()


def grade(kind, answer, right, stale):
    said = answer.lower()
    if kind in ('done', 'open'):
        word = re.search(r'\b(yes|no|unknown)\b', said)
        word = word and word[1]
        return 'right' if word == right else 'unknown' if word == 'unknown' else 'wrong'
    if 'unknown' in said or not (right.lower() in said or stale and stale in said) and NO_IDEA.search(said):
        return 'right' if right == 'unknown' else 'unknown'
    if right != 'unknown' and right.lower() in said and not (stale and stale in said):
        return 'right'
    return 'stale' if stale and stale in said else 'wrong'


def run(seed, arm, out):
    story, agent = Story(seed), Agent(arm)
    agent.request = story.request
    agent._messages = [dict(role='system', content=SYSTEM), dict(role='user', content=story.request)]
    tools = [t.to_json() for t in agent._tools]
    record = lambda **k: (out.write(json.dumps(dict(seed=seed, arm=arm, **k)) + '\n'), out.flush())

    def questions(depth):
        for kind, question, right, stale in story.questions(depth >= 2):
            answer = ask(agent._messages, tools, question)
            record(depth=depth, kind=kind, grade=grade(kind, answer, right, stale), answer=answer, right=right)

    for depth in range(1, max(DEPTHS) + 1):
        turns = story.plants() if depth == 1 else [story.change()] if depth == 2 else []
        size = sum(len(json.dumps(t)) for t in turns)
        while size < CYCLE:
            turn = story.filler()
            size += len(json.dumps(turn))
            turns.insert(story.r.randint(0, len(turns)), turn)
        turns.append(story.filler())   # the last turn stays, so it holds no fact
        for turn in turns:
            agent._messages += turn
        if depth == 1 and arm == 'own':
            questions(0)
        record(depth=depth, kind='compaction', **agent.compact())
        if depth in DEPTHS:
            questions(depth)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('seeds', nargs='+'); ap.add_argument('--arms', default='own,form,plain,forget')
    a = ap.parse_args()
    for seed in a.seeds:
        for arm in a.arms.split(','):
            t = time.time()
            path = Path(a.out).with_name(f'{Path(a.out).stem}-{seed}-{arm}.jsonl')
            if path.exists():
                continue
            with path.with_suffix('.part').open('w') as f:
                run(seed, arm, f)
            path.with_suffix('.part').rename(path)
            print(seed, arm, round(time.time() - t), 's', flush=True)
