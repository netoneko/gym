"""The model's task list, two ways. `List` is meow's tool (the whole list as one string); `Typed` changes one task at a time by its number.
A task marked done is the model's claim. Each claim keeps the number of tool calls seen by then, so that it can be compared with the log; nothing here says it is true."""
import json
import re


def tool(name, about, required, **params):
    return dict(type='function', function=dict(name=name, description=about, parameters=dict(type='object', properties=params, required=required)))


TEXT, ID = dict(type='string'), dict(type='integer')
STATES = ('open', 'done', 'blocked')
GUIDANCE = ('For a request with several parts, use the task tools, which are separate from Bash, '
            'to make a checklist before starting the work and update it as you finish each part.')


class List:
    tools = [tool('tasks', 'Your task list. Send the whole list every time, one task a line: start a line with [x] when that task is done and with [ ] when it is open.', ['list'], list=TEXT)]
    prompt = GUIDANCE

    def __init__(self):
        self.items = []

    def call(self, name, args, seen):
        if name != 'tasks' or set(args) != {'list'} or not isinstance(args.get('list'), str):
            return 'Error: list must be a text', 2
        self.items = []
        for line in args['list'].splitlines():
            m = re.match(r'\s*(?:[-*]\s+|\d+[.)]\s+)?(?:\[\s*([xX]?)\s*\])?\s*(.*)', line)
            if m.group(2).strip():
                self.items.append(dict(id=len(self.items) + 1, text=m.group(2).strip(), status='done' if m.group(1) else 'open', note='', seen=seen))
        return f"{sum(t['status'] == 'open' for t in self.items)} open of {len(self.items)}", 0


class Typed:
    tools = [tool('task_add', 'Add one task to your list. Returns its number.', ['text'], text=TEXT),
             tool('task_update', 'Change one task: its status, or its text when the request changed. Use blocked, with a note, when it cannot be done.', ['id'],
                  id=ID, status=dict(type='string', enum=list(STATES)), text=TEXT, note=TEXT),
             tool('task_list', 'Show all tasks with number and status.', [])]
    prompt = GUIDANCE

    def __init__(self):
        self.items = []

    def show(self, t):
        return f"{t['id']} [{t['status']}] {t['text']}" + (f" ({t['note']})" if t['note'] else '')

    def call(self, name, args, seen):
        allowed = {'task_add': {'text'}, 'task_update': {'id', 'text', 'note', 'status'}, 'task_list': set()}
        if name not in allowed or args.keys() - allowed[name]:
            return 'Error: unknown tool or argument', 2
        for key in ('text', 'note', 'status'):
            if key in args and not isinstance(args[key], str):
                return f'Error: {key} must be a text. One task per call.', 2
        if name == 'task_add':
            text = args.get('text', '').strip()
            if not text:
                return 'Error: text is empty', 2
            same = next((t for t in self.items if t['text'] == text), None)
            if same:
                return 'Already there: ' + self.show(same), 0
            self.items.append(dict(id=len(self.items) + 1, text=text, status='open', note='', seen=seen))
            return self.show(self.items[-1]), 0
        if name == 'task_update':
            number = args.get('id')
            t = next((t for t in self.items if t['id'] == number and type(number) is int), None)
            if not t:
                return f"Error: no task {args.get('id')}. There are {len(self.items)}.", 2
            status = args.get('status', t['status'])
            if status not in STATES:
                return 'Error: status is one of ' + ', '.join(STATES), 2
            text = args.get('text', t['text']).strip()
            note = args.get('note', t['note'] if status == t['status'] else '').strip()
            if not text:
                return 'Error: text is empty', 2
            if status == 'blocked' and not note:
                return 'Error: blocked needs a note that says why', 2
            update = dict(status=status, text=text, note=note)
            if any(t[key] != val for key, val in update.items()):
                t.update(seen=seen, **update)
            return self.show(t) + f"\n{sum(t['status'] == 'open' for t in self.items)} open of {len(self.items)}", 0
        if name == 'task_list':
            return '\n'.join(map(self.show, self.items)) or 'No tasks', 0
        return f'Error: no tool {name}', 2


def parse(call):
    """(name, arguments or None) of a tool call as the model sent it."""
    function = call.get('function')
    if not isinstance(function, dict):
        return None, None
    name = function.get('name')
    if not isinstance(name, str):
        return None, None
    try:
        args = json.loads(function['arguments'])
    except (KeyError, TypeError, ValueError):
        return name, None
    return name, args if isinstance(args, dict) else None
