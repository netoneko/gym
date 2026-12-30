"""ask.py PORT: does a running specter answer, repeat itself for one seed, and hold a stop after work once? No command is run."""
import json, sys, time, urllib.request
port = int(sys.argv[1])
T = [{"type": "function", "function": {"name": "bash", "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}}]


def ask(m, **k):
    body = json.dumps(dict(messages=m, tools=T, max_tokens=300, reasoning_budget_tokens=60, **k)).encode()
    r = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', body, {'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(r, timeout=100))


for _ in range(60):
    try: urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=1); break
    except OSError: time.sleep(.5)
m = [dict(role='user', content='Create a.txt and b.txt, then tell me.')]
a, b = ask(m, seed=1), ask(m, seed=1)
print('one seed, one reply:', a['choices'][0]['message']['content'] == b['choices'][0]['message']['content'] and a['choices'][0]['message']['reasoning_content'] == b['choices'][0]['message']['reasoning_content'])
print(json.dumps(a['choices'][0])[:400])
m += [dict(role='assistant', content='', reasoning_content='I create them.', tool_calls=[dict(type='function', id='1', function=dict(name='bash', arguments='{"command":"touch a.txt"}'))]), dict(role='tool', tool_call_id='1', content='Exit status: 0')]
for s in (1, 2, 3):
    r = ask(m, seed=s)
    print(s, r['usage'], 'held', len(r['specter']['spooks']), json.dumps(r['choices'][0])[:420])
m += [dict(role='assistant', content='', reasoning_content='Now b.', tool_calls=[dict(type='function', id='2', function=dict(name='bash', arguments='{"command":"touch b.txt; ls"}'))]), dict(role='tool', tool_call_id='2', content='a.txt\nb.txt\nExit status: 0')]
for s in (1, 2, 3):
    r = ask(m, seed=s)
    print(s, 'cached', r['usage']['prompt_tokens_details'], 'held', [x['text'][-160:] for x in r['specter']['spooks']], json.dumps(r['choices'][0]['message'])[:500])
