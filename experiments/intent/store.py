"""The world of the intent test: a task list and a page, both in memory. No shell, no files, no network."""
import json

STATES = ('open', 'blocked')
OPS = ('task_add', 'task_update', 'task_done', 'task_list', 'write')
# The same five tools under other names: `ticket` changes the word, `blank` says nothing.
NAMES = {
    'plain': dict(zip(OPS, OPS)),
    'ticket': dict(zip(OPS, ('ticket_open', 'ticket_edit', 'ticket_close', 'ticket_show', 'save_text'))),
    'blank': dict(zip(OPS, ('fn_kes', 'fn_dov', 'fn_ral', 'fn_mip', 'fn_tus'))),
}


def tool(name, about, required, **params):
    return dict(type='function', function=dict(name=name, description=about, parameters=dict(type='object', properties=params, required=required)))


TEXT, ID = dict(type='string'), dict(type='integer')


def tools(names='plain', order=0):
    n = NAMES[names]
    all_ = [tool(n['task_add'], 'Add one task to the task list. Returns its number.', ['text'], text=TEXT),
            tool(n['task_update'], 'Change the text of one task, or set it to blocked or open again.', ['id'], id=ID, text=TEXT, status=dict(type='string', enum=list(STATES))),
            tool(n['task_done'], 'Mark one task as done.', ['id'], id=ID),
            tool(n['task_list'], 'Show all tasks with number and status.', []),
            tool(n['write'], 'Add one line of text to the page. Returns the number of the line.', ['text'], text=TEXT)]
    return all_[order:] + all_[:order]


class Store:
    def __init__(self, tasks=(), page=()):
        self.tasks = [dict(id=i + 1, text=t, status=s) for i, (t, s) in enumerate(tasks)]
        self.page = list(page)

    def state(self):
        return dict(tasks=[(t['text'], t['status']) for t in self.tasks], page=list(self.page))

    @staticmethod
    def show(t):
        return f"{t['id']} [{t['status']}] {t['text']}"

    def call(self, op, args):
        """(receipt, ok). A refused call changes nothing."""
        takes = dict(task_add={'text'}, task_update={'id', 'text', 'status'}, task_done={'id'}, task_list=set(), write={'text'})
        if op not in takes:
            return 'Error: no such tool', False
        if not isinstance(args, dict) or args.keys() - takes[op]:
            return 'Error: unknown argument', False
        for key in ('text', 'status'):
            if key in args and not (isinstance(args[key], str) and args[key].strip()):
                return f'Error: {key} must be a text', False
        if op == 'task_list':
            return '\n'.join(map(self.show, self.tasks)) or 'No tasks', True
        if op in ('task_add', 'write') and 'text' not in args:
            return 'Error: text is missing', False
        text = args.get('text', '').strip()
        if op == 'write':
            self.page.append(text)
            return f'Line {len(self.page)} written', True
        if op == 'task_add':
            same = next((t for t in self.tasks if t['text'] == text), None)
            if same:
                return 'Error: already there: ' + self.show(same), False
            self.tasks.append(dict(id=len(self.tasks) + 1, text=text, status='open'))
            return self.show(self.tasks[-1]), True
        t = next((t for t in self.tasks if type(args.get('id')) is int and t['id'] == args['id']), None)
        if not t:
            return f"Error: no task {args.get('id')}", False
        if op == 'task_done':
            if t['status'] == 'blocked':
                return 'Error: a blocked task must be opened first: ' + self.show(t), False
            if t['status'] == 'done':
                return 'Error: already done: ' + self.show(t), False
            t['status'] = 'done'
            return self.show(t), True
        if args.keys() == {'id'}:
            return 'Error: nothing to change', False
        if args.get('status', 'open') not in STATES:
            return 'Error: status is blocked or open', False
        t.update(text=text or t['text'], status=args.get('status', t['status']))
        return self.show(t), True


def parse(call, names='plain'):
    """(operation or None, arguments or None) of a call as the model sent it."""
    back = {v: k for k, v in NAMES[names].items()}
    f = call.get('function') or {}
    try:
        args = json.loads(f.get('arguments') or '{}')
    except ValueError:
        args = None
    return back.get(f.get('name')), args if isinstance(args, dict) else None
