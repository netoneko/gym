"""talk.py: Bonsai's conversation format, as sage-specter's format.rs writes and reads it. A message may carry `_note`: a note of the runtime, put behind the last answer."""
import json, re
BEFORE = "# Tools\n\nYou have access to the following functions:\n\n<tools>"
AFTER = "\n</tools>\n\nIf you choose to call a function ONLY reply in the following format with NO suffix:\n\n<tool_call>\n<function=example_function_name>\n<parameter=example_parameter_1>\nvalue_1\n</parameter>\n<parameter=example_parameter_2>\nThis is the value for the second parameter\nthat can span\nmultiple lines\n</parameter>\n</function>\n</tool_call>\n\n<IMPORTANT>\nReminder:\n- Function calls MUST follow the specified format: an inner <function=...></function> block must be nested within <tool_call></tool_call> XML tags\n- Required parameters MUST be specified\n- You may provide optional reasoning for your function call in natural language BEFORE the function call, but NOT after\n- If there is no function call available, answer the question like normal with your current knowledge and do not tell the user about function calls\n</IMPORTANT>"
def block(role, text): return f'<|im_start|>{role}\n{text}<|im_end|>\n'
def value(v): return v if isinstance(v, str) else str(v) if v is None or isinstance(v, bool) else json.dumps(v, ensure_ascii=False)
def render(M, tools):
    T = [(m.get('content') or '').strip() for m in M]; out = ''
    last = max(i for i, m in enumerate(M) if m['role'] == 'user')
    f = lambda t: json.dumps(dict(type='function', function=dict(name=t['function']['name'], description=t['function'].get('description', ''), parameters=t['function'].get('parameters', {}))), ensure_ascii=False)
    sys = T[0] if M[0]['role'] == 'system' else ''
    out += block('system', BEFORE + ''.join('\n' + f(t) for t in tools) + AFTER + ('\n\n' + sys if sys else ''))
    for i, m in enumerate(M):
        r, note = m['role'], '\n\n' + m['_note'] if m.get('_note') else ''
        if r == 'system': assert i == 0
        elif r == 'user': out += block('user', T[i] + note)
        elif r == 'assistant':
            out += '<|im_start|>assistant\n' + (f"<think>\n{(m.get('reasoning_content') or '').strip()}\n</think>\n\n" if i > last else '') + T[i]
            for n, c in enumerate(m.get('tool_calls') or []):
                c = c['function']; out += ('\n' if n else '\n\n' if T[i] else '') + f"<tool_call>\n<function={c['name']}>\n" + ''.join(f'<parameter={k}>\n{value(v)}\n</parameter>\n' for k, v in json.loads(c['arguments'] or '{}').items()) + '</function>\n</tool_call>'
            out += '<|im_end|>\n'
        else:
            out += ('<|im_start|>user' if M[i - 1]['role'] != 'tool' else '') + f'\n<tool_response>\n{T[i]}\n</tool_response>' + note + ('<|im_end|>\n' if i + 1 == len(M) or M[i + 1]['role'] != 'tool' else '')
    return out + '<|im_start|>assistant\n<think>\n'
def reply(written, calls, prefix):
    """The assistant message for what was written. calls: [(name, arguments)] as Socrates read them. prefix: names the calls."""
    w = re.sub(r'(<\|im_end\|>|<\|endoftext\|>)+$', '', written); thought, closed, rest = w.partition('</think>')
    if not closed: thought, _, _ = w.partition('<tool_call>'); rest = ''   # a call inside an open thought, or nothing but a thought
    m = dict(role='assistant', content=rest.partition('<tool_call>')[0].strip(), reasoning_content=thought.strip())
    if calls: m['tool_calls'] = [dict(type='function', id=f'{prefix}-{i}', function=dict(name=n, arguments=json.dumps(a, ensure_ascii=False))) for i, (n, a) in enumerate(calls)]
    return m
