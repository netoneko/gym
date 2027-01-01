"""Which tool results reached the model late: after it had made other calls than the one they answer. See docs/batched-results.md.

    python3 late.py FILE...      a log of meow or the proxy (.jsonl, .jsonl.xz)
"""
import json, lzma, sys

def late(requests):
    """One number for each request that ends in a tool result: how many turns with calls lie between that result and its own call. 0 is right."""
    out = []
    for messages in requests:
        if not messages or messages[-1].get('role') != 'tool': continue
        own, n = messages[-1].get('tool_call_id'), 0
        for m in reversed(messages[:-1]):
            if m.get('role') == 'assistant' and m.get('tool_calls'):
                if any(c.get('id') == own for c in m['tool_calls']): break
                n += 1
        out.append(n)
    return out

def requests(path):
    with (lzma.open(path, 'rt', errors='replace') if path.endswith('.xz') else open(path, errors='replace')) as f:
        for line in f:
            try: r = json.loads(line)
            except ValueError: continue
            q = r.get('asked') or r.get('request')
            if isinstance(q, dict) and isinstance(q.get('messages'), list) and r.get('kind', 'turn') == 'turn': yield q['messages']

if __name__ == '__main__':
    runs = hit = results = bad = 0
    for p in sys.argv[1:]:
        n = late(requests(p))
        if not n: continue
        k = sum(x > 0 for x in n); runs += 1; hit += k > 0; results += len(n); bad += k
        if k: print(f"{p}: {k} of {len(n)} late, by up to {max(n)} turns")
    print(f"{runs} runs, {hit} with late results; {results} results, {bad} late")
