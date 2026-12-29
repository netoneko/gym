"""Read only completed attempts. No commands from the dataset are executed."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys


def finished(path):
    with path.open('rb') as src:
        for line in src:
            if line.endswith(b'\n'):
                r = json.loads(line)
                if r.get('reward') in (0, 1) and r.get('exit') is not None:
                    yield r


def render(request):
    # Text-only subset of this GGUF's template. gym adds BOS.
    messages = request['messages']
    roles = [m['role'] for m in messages]
    if roles not in (['system', 'user'], ['system', 'user', 'assistant', 'tool']):
        raise ValueError(roles)
    tools = json.dumps(request['tools'], ensure_ascii=False)
    s = ('[SYSTEM_PROMPT]' + messages[0]['content'] + '[/SYSTEM_PROMPT]'
         '[AVAILABLE_TOOLS]' + tools + '[/AVAILABLE_TOOLS]'
         '[INST]' + messages[1]['content'] + '[/INST]')
    if len(messages) == 4:
        a = messages[2]
        if a.get('reasoning_content'):
            raise ValueError('unsupported thinking history')
        s += a.get('content') or ''
        for call in a['tool_calls']:
            f = call['function']
            s += '[TOOL_CALLS]' + f['name'] + '[ARGS]' + (f['arguments'] or '{}')
        s += '</s>[TOOL_RESULTS]' + messages[3]['content'] + '[/TOOL_RESULTS]'
    return s


def example(mode, turns):
    i = int(mode == 'decision')
    if len(turns) <= i:
        return
    turn = turns[i]
    if turn['status'] != 200 or turn['kind'] != 'turn':
        return
    req = turn['request']
    if req.get('tool_choice') != 'auto' or len(req['messages']) != 2+2*i:
        return
    if turn['response']['usage']['prompt_tokens'] > 480:
        return
    choice = turn['response']['choices'][0]
    msg = choice['message']
    calls = msg.get('tool_calls') or []
    if choice['finish_reason'] != ('tool_calls' if calls else 'stop'):
        return
    if msg.get('reasoning_content') or (calls and msg.get('content')):
        return
    prefix = render(req)
    if i:
        if len(req['messages'][2].get('tool_calls', [])) != 1:
            return
        return prefix, int(bool(calls))
    if not calls:
        return
    f = calls[0]['function']
    if mode == 'name' and f['name'] in ('bash', 'write_text'):
        return prefix+'[TOOL_CALLS]', int(f['name'] == 'write_text')
    if mode == 'args' and f['name'] == 'write_text':
        value = json.loads(f['arguments'])['text']
        return prefix+'[TOOL_CALLS]write_text[ARGS]', int(chr(92) in value)


def run_specs():
    for suite in ('literal', 'tasks50'):
        for arm in ('bash', 'bash+write'):
            for rnd in range(1, 4):
                yield suite, arm, f'{suite}-ministral-{rnd}-{arm}'


def run_names():
    return (name for _, _, name in run_specs())


def task_path(task):
    if not task or not all(c.isascii() and (c.isalnum() or c == '-') for c in task):
        raise ValueError(task)
    return Path(f'system-bg12000-r0-{task}') / 'requests.jsonl'


def build(root, mode):
    counts = collections.Counter()
    for suite, arm, name in run_specs():
        run = root / name
        rows = list(finished(run/'rows.jsonl'))
        print(run.name, sum(r['reward'] for r in rows), len(rows), file=sys.stderr)
        for r in rows:
            task = r['task']
            path = run / task_path(task)
            raw = path.read_bytes()
            turns = [json.loads(line) for line in raw.splitlines()]
            if suite == 'literal' and task == 'lit-percent' and arm == 'bash+write':
                call = turns[0]['response']['choices'][0]['message']['tool_calls'][0]
                value = json.loads(call['function']['arguments'])['text']
                print(task, 'requested/returned trailing slashes',
                      *[len(x)-len(x.rstrip(chr(92))) for x in (r['instruction'], value)],
                      'reward', r['reward'], file=sys.stderr)
            if suite == 'tasks50' and arm == 'bash':
                names = [call['function']['name'] for t in turns
                         for c in (t.get('response') or {}).get('choices', [])
                         for call in c['message'].get('tool_calls', [])]
                counts.update(names)
                counts['no_calls'] += not names
                counts['only_bash_offered'] += all(
                    [tool['function']['name'] for tool in t['request']['tools']] == ['bash']
                    for t in turns)
                counts['one'] += names == ['bash']
                if task == 'ic-2':
                    print(task, len(turns), names.count('bash'), r['wall_s'],
                          r['exit'], r['reward'], file=sys.stderr)
            source = {'decision': ('tasks50','bash'), 'name': (suite,'bash+write'),
                      'args': ('literal','bash+write')}[mode]
            if (suite, arm) != source or r['exit'] != 0 or r['http_errors']:
                continue
            item = example(mode, turns)
            if item:
                prompt, label = item
                turn = turns[int(mode == 'decision')]
                messages = turn['request']['messages']
                result = messages[-1]['content'] if mode == 'decision' else ''
                row = dict(task=task, suite=suite, run=run.name, mode=mode, prompt=prompt,
                           label=label, source_sha256=hashlib.sha256(raw).hexdigest(),
                           logged_prompt_tokens=turn['response']['usage']['prompt_tokens'],
                           result_chars=len(result), result_error=bool(re.search(r'\berror\b', result, re.I)))
                if mode == 'args':
                    user = messages[1]['content']
                    row.update(user_backslash=chr(92) in user,
                               user_slash_word='backslash' in user.casefold())
                yield row
    print(counts, file=sys.stderr)


if __name__ == '__main__':
    for row in build(Path(sys.argv[1]), sys.argv[2]):
        print(json.dumps(row))
