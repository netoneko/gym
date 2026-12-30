"""meow.py, unchanged, with another way to compact: POLICY=own|list|forget. Runs in the box as: python3 policy.py < request

own     meow's code as it is: the model's summary, put after the earlier ones
list    no model: one line per command with its status, first output line and error lines; a repeated command keeps its latest result
forget  only the request
All keep the request and the last turn word for word. LIST_CHARS bounds the list, the oldest lines go first.
"""
import json, os, re, sys, time
ERROR = re.compile(r'error|fail|cannot|denied|not found|no such|traceback|panick|illegal|exceeded', re.I)
HERE = os.path.dirname(os.path.abspath(__file__))


def line(command, content):
    output, _, status = content.rpartition('\nExit status: ')
    shown = [x.strip() for x in (output or content).splitlines() if x.strip()]
    keep = shown[:1] + [x for x in shown[1:] if ERROR.search(x)][:2]
    return '$ %s -> %s: %s' % (' ; '.join(x.strip() for x in command.splitlines() if x.strip())[:160], status or '?', ' | '.join(x[:120] for x in keep) or '(no output)')


def install(API, policy):
    if policy == 'own':
        return

    def _summarize(self):
        msgs = self._messages
        first = next((i for i, m in enumerate(msgs) if m.get('role') == 'user'), None)
        last = max((i for i, m in enumerate(msgs) if m.get('role') == 'assistant'), default=None)
        if first is None or last is None or last <= first + 1:
            return
        if not hasattr(self, 'request'):
            self.request, self.lines = msgs[first]['content'], []
        t = time.time()
        if policy == 'list':
            results = {m['tool_call_id']: m['content'] for m in msgs if m.get('role') == 'tool'}
            for m in msgs[first + 1:last]:
                for call in m.get('tool_calls') or []:
                    try:
                        command = '\n'.join(str(v) for k, v in json.loads(call['function']['arguments']).items() if k != 'timeout')
                    except (ValueError, AttributeError, TypeError):
                        command = call['function']['arguments']
                    new = line(command, results.get(call['id'], ''))
                    head = new.split(' -> ')[0]
                    self.lines = [x for x in self.lines if x.split(' -> ')[0] != head] + [new]
            while sum(map(len, self.lines)) > int(os.environ['LIST_CHARS']):
                self.lines.pop(0)
        notes = '\n\nCommands run so far, with exit status and the start of the output:\n' + '\n'.join(self.lines) if self.lines else ''
        self._messages = msgs[:first] + [dict(role='user', content=self.request + notes), {k: v for k, v in msgs[last].items() if k != 'reasoning_content'}] + msgs[last + 1:]
        self._compactions += 1
        self._log({'policy': policy}, t, 200, {'notes': notes}, 'compact')
    API._summarize = _summarize


if __name__ == '__main__':
    source = open(os.path.join(HERE, 'meow.py')).read()
    main = 'if __name__ == "__main__":'
    assert source.count(main) == 1
    sys.path.insert(0, HERE)
    # its own namespace: meow.py uses names like `line` at the top level
    exec(compile(source.replace(main, 'install_policy(API, %r)\n%s' % (os.environ['POLICY'], main)), 'meow.py', 'exec'), {'__name__': '__main__', '__file__': os.path.join(HERE, 'meow.py'), 'install_policy': install})
