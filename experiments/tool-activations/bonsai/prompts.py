"""Prompts and labels for Ternary-Bonsai 9B from finished runs. Nothing from the transcripts is executed."""
import json
from pathlib import Path
import re

MARK = '\n\nIf you choose to call a function ONLY reply in the following format with NO suffix:\n\n<tool_call>\n<function=example_function_name>\n<parameter=example_parameter_1>\nvalue_1\n</parameter>\n<parameter=example_parameter_2>\nThis is the value for the second parameter\nthat can span\nmultiple lines\n</parameter>\n</function>\n</tool_call>\n\n<IMPORTANT>\nReminder:\n- Function calls MUST follow the specified format: an inner <function=...></function> block must be nested within <tool_call></tool_call> XML tags\n- Required parameters MUST be specified\n- You may provide optional reasoning for your function call in natural language BEFORE the function call, but NOT after\n- If there is no function call available, answer the question like normal with your current knowledge and do not tell the user about function calls\n</IMPORTANT>'
CLOSE = '\n</think>\n\n'
CALL = '<tool_call>\n<function='


def value(x):
    return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)


def tool(t):
    # as llama-server passes it to the template: with an empty description when there is none
    f = dict(t['function'])
    return dict(t, function={'name': f.pop('name'), 'description': f.pop('description', ''), **f})


def render(request):
    """The model's chat template for system, user, then pairs of a call and its result, up to the opened <think>."""
    first, *rest = request['messages']
    s = '<|im_start|>system\n# Tools\n\nYou have access to the following functions:\n\n<tools>'
    s += ''.join('\n' + json.dumps(tool(t), ensure_ascii=False) for t in request['tools']) + '\n</tools>' + MARK
    s += '\n\n' + first['content'].strip() + '<|im_end|>\n'
    for i, m in enumerate(rest):
        text = (m.get('content') or '').strip()
        if m['role'] == 'user':
            s += '<|im_start|>user\n' + text + '<|im_end|>\n'
        elif m['role'] == 'assistant':
            s += '<|im_start|>assistant\n<think>\n' + (m.get('reasoning_content') or '').strip() + CLOSE + text
            for j, c in enumerate(m['tool_calls']):
                f = c['function']
                s += ('\n\n' if text and not j else '\n' if j else '') + CALL + f['name'] + '>\n'
                for k, v in json.loads(f['arguments'] or '{}').items():
                    s += f'<parameter={k}>\n{value(v)}\n</parameter>\n'
                s += '</function>\n</tool_call>'
            s += '<|im_end|>\n'
        else:
            if rest[i-1]['role'] != 'tool':
                s += '<|im_start|>user'
            s += '\n<tool_response>\n' + text + '\n</tool_response>'
            if i + 1 == len(rest) or rest[i+1]['role'] != 'tool':
                s += '<|im_end|>\n'
    return s + '<|im_start|>assistant\n<think>\n'


def turns(run, task):
    with open(run / f'system-bg12000-r0-{task}' / 'requests.jsonl') as f:
        return [t for t in map(json.loads, f) if t['kind'] == 'turn' and t['status'] == 200]


def build(root):
    """Rows of the three contrasts. `point`: before = the end of the prompt, after = behind the closed thinking."""
    root = Path(root)
    for suite, arm in (('tasks50', 'bash'), ('tasks50', 'bash+write'), ('literal', 'bash+write')):
        run = root / f'{suite}-b9yoga-1-{arm}'
        for r in map(json.loads, open(run / 'rows.jsonl')):
            t = turns(run, r['task'])
            base = dict(task=r['task'], suite=suite, arm=arm, reward=r['reward'])
            if suite == 'tasks50' and len(t) > 1 and len(t[1]['request']['messages']) == 4:
                q, a = t[1]['request'], t[1]['response']['choices'][0]['message']
                think, result = a.get('reasoning_content') or '', q['messages'][-1]['content']
                row = dict(base, mode='decision', label=int(bool(a.get('tool_calls'))), thinking=think, result=result,
                           result_chars=len(result), result_error=bool(re.search(r'\berror\b', result, re.I)),
                           exit_status=int((re.search(r'Exit status: (\d+)\s*$', result) or [0, 0])[1]),
                           logged_tokens=t[1]['response']['usage']['prompt_tokens'])
                p = render(q)
                yield dict(row, point='before', prompt=p)
                yield dict(row, point='after', prompt=p + think.strip() + CLOSE)
            if arm == 'bash+write' and t:
                q, a = t[0]['request'], t[0]['response']['choices'][0]['message']
                calls = a.get('tool_calls') or []
                if not calls:
                    continue
                f, user = calls[0]['function'], q['messages'][1]['content']
                p = render(q) + (a.get('reasoning_content') or '').strip() + CLOSE + '<tool_call>\n<function' # the next token joins `=` and the name's start
                row = dict(base, user_backslash='\\' in user, user_slash_word='backslash' in user.casefold(), point='after')
                yield dict(row, mode='name', label=int(f['name'] == 'write_text'), prompt=p)
                if f['name'] == 'write_text' and suite == 'literal':
                    yield dict(row, mode='args', label=int('\\' in json.loads(f['arguments'])['text']), prompt=p + '=write_text>\n')
