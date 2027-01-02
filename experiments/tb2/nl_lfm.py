"""nl_lfm.py OUT SEED TASK..: nl.py with LFM3 in place of Bonsai. Everything is the same but how the messages are written: LFM3's calls, thoughts and ends look like Bonsai's; its tools, its tool results and its first token do not. CHOICE: temperature and top-p, 0.7 0.8 if not given.
nl_lfm.py --check TEMPLATE.json: what render writes is what the template in the model file writes (needs jinja2)."""
import json, os, shlex, subprocess, sys, traceback
from pathlib import Path
import nl, tb
from tb import joined, talk
FIRST = 124894   # <|startoftext|>; the tokenizer does not add it
def value(v): return v if isinstance(v, str) else 'null' if v is None else ('true' if v else 'false') if isinstance(v, bool) else json.dumps(v, ensure_ascii=False)
def call(c): c = c['function']; return f"<tool_call>\n<function={c['name']}>\n" + ''.join(f'<parameter={k}>\n{value(v)}\n</parameter>\n' for k, v in json.loads(c['arguments'] or '{}').items()) + '</function>\n</tool_call>'
def render(M, tools):
    sys_ = M[0]['content'] if M[0]['role'] == 'system' else ''; M = M[1:] if M[0]['role'] == 'system' else M; last = max(i for i, m in enumerate(M) if m['role'] == 'user')
    t = '<tools>\n' + '\n'.join(json.dumps(t['function'], ensure_ascii=False) for t in tools) + '\n</tools>' if tools else ''; s = '\n\n'.join(x for x in (sys_, t) if x); out = f'<|im_start|>system\n{s}<|im_end|>\n' if s else ''
    for i, m in enumerate(M):
        r, c = m['role'], m.get('content') or ''; assert '_note' not in m
        if r == 'assistant': c = (f"<think>{m.get('reasoning_content') or ''}</think>" if i > last else '<think></think>') + c + '\n\n'.join(map(call, m.get('tool_calls') or []))
        elif r == 'tool' and '<tool_response>' not in c: c = f'<tool_response>\n{c}\n</tool_response>'
        out += f'<|im_start|>{r}\n{c}<|im_end|>\n'
    return out + '<|im_start|>assistant\n<think>'
class Socrates(tb.live.Socrates):
    def __init__(self, c): self.p = subprocess.Popen(shlex.split(c), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors='replace', bufsize=1); self.read = self.new = 0   # its loader prints half of a letter
    def tokens(self, text): T = super().tokens(text); return [FIRST] + T if text.startswith('<|im_start|>system') else T
def check(f):
    import jinja2, re
    T = json.loads(Path(f).read_text()); env = jinja2.Environment(trim_blocks=True, lstrip_blocks=True, extensions=['jinja2.ext.loopcontrols']); env.filters['tojson'] = lambda x: json.dumps(x, ensure_ascii=False); t = env.from_string(re.sub(r'\{%- (end)?generation -%\}', '{%- if true -%}{%- endif -%}', T['template'])); n = 0
    for p in sorted((Path(os.environ['TB2']) / 'runs/nl3').glob('*/receipts')):
        B = lambda h: (p / 'blobs' / h).read_text(); M = []
        for r in map(json.loads, open(p / 'receipts.jsonl')):
            if r['kind'] == 'begin': M = [dict(role='system', content=B(r['system_blob'])), dict(role='user', content=B(r['request_blob']))]
            if r['kind'] == 'turn': m = json.loads(B(r['message_blob'])); M += [m] + [dict(role='tool', tool_call_id=c['id'], content=d['result']) for c, d in zip(m.get('tool_calls') or [], json.loads(B(r['did_blob'])))]
        for X in (M[:2], M, M + [dict(role='user', content='And now?')]):
            Y = [dict(m, tool_calls=[dict(c, function=dict(c['function'], arguments=json.loads(c['function']['arguments']))) for c in m['tool_calls']]) if m.get('tool_calls') else m for m in X]; a, b = render(X, joined.TOOLS), t.render(messages=Y, tools=joined.TOOLS, add_generation_prompt=True, bos_token=''); n += 1
            if a != b: i = next(i for i, (x, y) in enumerate(zip(a + '\0', b + '\1')) if x != y); print('BAD', p.parent.name, repr(a[i - 60:i + 60]), repr(b[i - 60:i + 60])); return
    print(n, 'the same')
if __name__ == '__main__':
    if sys.argv[1] == '--check': check(sys.argv[2])
    else:
        talk.render = render; out, model = Path(sys.argv[1]), None; out.mkdir(parents=True, exist_ok=True); choice = tuple(map(float, os.environ.get('CHOICE', '0.7 0.8').split())); J = tb.Joined.turn
        tb.Joined.turn = lambda self, st, name, seed, c=None, **k: J(self, st, name, seed, choice, **k)
        for n in sys.argv[3:]:
            if (out / n).exists(): continue
            try: model = model or Socrates(os.environ['SOCRATES']); r = nl.run(out / n, n, int(sys.argv[2]), model)
            except Exception as e: traceback.print_exc(); model and model.p.kill(); model = None; r = dict(task=n, end='broken', passed=False, why=repr(e)[:300])
            with open(out / 'rows.jsonl', 'a') as f: f.write(json.dumps(r) + '\n')
