"""One row of measures per turn of a meow run, from its log alone. Nothing is measured while the agent runs.

    turns.py RUN.jsonl[.xz] ... > turns.jsonl        turns.py --table RUN.jsonl ...
"""
import json
import lzma
from pathlib import Path
import re
import sys

URL = re.compile(r'https?://[^\s"\'<>\\`)\]}|]+')
VIDEO = re.compile(r'(?:[?&]v=|youtu\.be/|/embed/|/shorts/)([\w-]{11})(?![\w-])')
WORD = re.compile(r'\w+')


def read(path):
    with (lzma.open if str(path).endswith('.xz') else open)(path, 'rt') as f:
        return [json.loads(line) for line in f]


def tools_of(message):
    out = []
    for call in message.get('tool_calls') or []:
        function = call['function']
        try:
            args = json.loads(function['arguments'])
            text = '\n'.join(str(v) for v in args.values())
        except (ValueError, AttributeError):
            text = function['arguments']
        out.append((call.get('id'), function['name'], text))
    return out


def alike(a, b):
    """Shared words over all words: 1 is the same set of words."""
    return len(a & b) / len(a | b) if a | b else 1.


def rows(path):
    records = read(path)
    turns = [r for r in records if r['kind'] == 'turn' and r['response'].get('choices')]
    results = {m['tool_call_id']: m['content'] for r in turns for m in r['request']['messages'] if m['role'] == 'tool'}
    first = turns[0]['request']['messages']
    known = '\n'.join(str(m['content']) for m in first)   # everything the model was shown and did not write itself
    lines, commands, out, segment = set(), [], [], 0
    for r in records:
        if r['kind'] == 'compact':
            segment += 1
        if r not in turns:
            continue
        choice, usage = r['response']['choices'][0], r['response'].get('usage', {})
        message = choice['message']
        calls = tools_of(message)
        text = '\n'.join(t for _, _, t in calls)
        words = set(WORD.findall(text.lower()))
        likeness = [alike(words, w) for w in commands]
        written = text or message.get('content') or ''
        links = sorted({u.rstrip('.,;:*') for u in URL.findall(written)})
        videos = sorted(set(VIDEO.findall(written)))
        shown = [results[i] for i, _, _ in calls if i in results]
        result = '\n'.join(shown)
        got = {s for line in result.splitlines() if (s := line.strip()) and not s.startswith('Exit status:')}
        row = dict(
            run=Path(path).name.split('.')[0], seq=r['seq'], turn=len(out) + 1, segment=segment, seconds=round(r['latency_s'], 2),
            prompt_tokens=usage.get('prompt_tokens'), cached=(usage.get('prompt_tokens_details') or {}).get('cached_tokens'),
            written_tokens=usage.get('completion_tokens'), finish=choice['finish_reason'],
            thinking_chars=len(message.get('reasoning_content') or ''), tools=[n for _, n, _ in calls],
            # the closest earlier call, and how many turns ago it was
            likeness=round(max(likeness), 3) if calls and likeness else None,
            ago=len(commands) - max(range(len(likeness)), key=lambda i: (likeness[i], i)) if calls and likeness else None,
            links=len(links), links_shown=sum(u in known for u in links),
            videos=len(videos), videos_shown=sum(v in known for v in videos),
            exit=[int(m) for m in re.findall(r'Exit status: (-?\d+)', result)], result_chars=len(result),
            result_lines=len(got), new_lines=len(got - lines),
            new_links=len({u for u in URL.findall(result) if u not in known}))
        out.append(row)
        if calls:
            commands.append(words)
        lines |= got
        known += '\n' + result
    return out


def main():
    table = sys.argv[1:2] == ['--table']
    for path in sys.argv[1 + table:]:
        for row in rows(path):
            if not table:
                print(json.dumps(row))
                continue
            print('{run:>3} {turn:3} s{segment} {seconds:5.1f}s {prompt_tokens:5} +{written_tokens:<4} {tool:12} like {likeness!s:5} ago {ago!s:4} '
                  'links {links_shown}/{links} videos {videos_shown}/{videos} exit {exit} new {new_lines}/{result_lines}'.format(tool='+'.join(row['tools']) or row['finish'], **row))


if __name__ == '__main__':
    main()
