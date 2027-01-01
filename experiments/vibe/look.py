"""What the proxy recorded of a run, in one form for both harnesses."""
import json
def reply(answer):
    """Text, thought, calls [name, arguments], usage and the reason for the end, of a streamed or a whole answer."""
    a = answer or ''; text, think, calls, use, end = '', '', {}, {}, None
    if a.startswith('{'):
        j = json.loads(a)
        if 'choices' not in j: return dict(text='', think='', calls=[], use={}, end=None, error=a[:300])
        m = j['choices'][0]['message']; text, think, end, use = m.get('content') or '', m.get('reasoning_content') or '', j['choices'][0]['finish_reason'], dict(j['usage'], **(j.get('timings') or {})); calls = {i: [c['function']['name'], c['function']['arguments']] for i, c in enumerate(m.get('tool_calls') or [])}
    for l in a.split('\n') if not a.startswith('{') else []:
        if not l.startswith('data: {'): continue
        e = json.loads(l[6:]); use = {**use, **(e.get('usage') or {}), **(e.get('timings') or {})}
        for c in e.get('choices', []):
            d = c.get('delta') or {}; text += d.get('content') or ''; think += d.get('reasoning_content') or ''; end = c.get('finish_reason') or end
            for f in d.get('tool_calls') or []: x = calls.setdefault(f.get('index', 0), ['', '']); x[0] += f['function'].get('name') or ''; x[1] += f['function'].get('arguments') or ''
    return dict(text=text, think=think, calls=list(calls.values()), use=use, end=end)
def turns(run): return [dict(json.loads(l), reply=reply(json.loads(l)['answer'])) for l in open(f'{run}/requests.jsonl')]
def measure(run):
    T = [t for t in turns(run) if t['asked'] and t['path'].startswith('/v1/chat')]; C = [json.dumps(c) for t in T for c in t['reply']['calls']]; u = lambda k: sum(t['reply']['use'].get(k) or 0 for t in T); bad = sum(1 for c in C if not valid(json.loads(c)[1]))
    return dict(requests=len(T), calls=len(C), repeated=len(C) - len(set(C)), broken_arguments=bad, first_prompt=T[0]['reply']['use'].get('prompt_tokens') if T else None, peak=max([(t['reply']['use'].get('total_tokens') or 0) for t in T], default=0), read=u('prompt_n'), cached=u('cache_n'), written=u('completion_tokens'), read_s=round(u('prompt_ms') / 1000, 1), write_s=round(u('predicted_ms') / 1000, 1), first_call=next((t['at'] for t in T if t['reply']['calls']), None), http=sorted({t['status'] for t in T} - {200}), last=T[-1]['reply']['text'] if T else '', tools=sorted({json.loads(c)[0] for c in C}))
def valid(s):
    try: json.loads(s or '{}'); return True
    except ValueError: return False
