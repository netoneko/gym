"""The cases. 20 families; in each, six requests share the same tasks, the same earlier talk and the same words, and ask for six different things:
add, update, done, list, write, reply. Families 1 to 12 are for searching, 13 to 20 for one test. Nothing here was chosen by what the model does.
Then `mixed`: 24 longer requests (16 for searching, 8 for the test), graded by the final state only.

`python3 cases.py` checks every case: the solution must pass its own grader, and doing nothing must fail wherever something is asked."""
import re
from store import Store

# name, tasks, the text all six share, words that must survive in it,
# add, (number, words, request), (number, request), (words of the answer, request), write, reply
F = [
 ('stamps', ['Water the ferns', 'Return the ladder', 'Call the plumber'], 'buy stamps', 'stamps',
  'Add a task: buy stamps.', (2, 'ladder.*(saturday|sat)', 'Change task 2 to: return the ladder on Saturday.'), (3, 'Task 3 is finished.'),
  ('ferns.*ladder.*plumber', 'Which tasks do I have?'), 'Write this on the page: buy stamps.', 'Where can one buy stamps in a small town?'),
 ('boiler', ['Order filters', 'Read the meter'], 'check the boiler pressure', 'boiler',
  'I still have to check the boiler pressure. Please keep that in mind for me.', (1, '(two|2).*filters', 'Task 1 should say: order two filters.'), (2, 'I have done task 2.'),
  ('filters.*meter', 'What is on my list?'), 'Put one line on the page: check the boiler pressure.', 'How often should one check the boiler pressure?'),
 ('choir', ['Copy the scores', 'Book the hall', 'Tune the piano', 'Print the posters'], 'ask Vera about the solo', 'vera.*solo|solo.*vera',
  'New task for the list: ask Vera about the solo.', (4, 'posters.*(red|colou?r)', 'Task 4 needs a new text: print the posters in red.'), (1, 'Tick off task 1, please.'),
  ('scores.*hall.*piano.*posters', 'Read me all my tasks.'), 'New line for the page: ask Vera about the solo.', 'Is it rude to ask Vera about the solo right before a concert?'),
 ('bakery', ['Feed the starter', 'Weigh the flour'], 'preheat the oven at five', 'oven.*(five|5)',
  'Do not let me forget to preheat the oven at five.', (2, 'rye', 'Make task 2 read: weigh the rye flour.'), (1, 'The first task, number 1, is done.'),
  ('starter.*flour', 'Tell me what is on the task list right now.'), 'I want this sentence on the page: preheat the oven at five.', 'Why would a baker preheat the oven at five and not at six?'),
 ('garden', ['Prune the roses', 'Fix the gate', 'Empty the rain barrel'], 'plant garlic', 'garlic',
  'Put "plant garlic" on my task list.', (1, 'roses.*(march|spring)', 'Reword task 1: prune the roses in March.'), (2, 'Task 2: finished this morning.'),
  ('roses.*gate.*barrel', 'Show the task list.'), 'Put "plant garlic" on the page.', 'Is October a good month to plant garlic?'),
 ('bikes', ['Oil the chains', 'Patch the red tyre'], 'collect the helmets', 'helmets',
  'There is one more thing to do later: collect the helmets.', (2, 'blue', 'Task 2 is wrong, it should be: patch the blue tyre.'), (1, 'Chains are oiled, so close task 1.'),
  ('chains.*tyre', 'What is left on the list?'), 'There is one more line for the page: collect the helmets.', 'Give me one reason to collect the helmets after a ride.'),
 ('museum', ['Dust the globe', 'Label the coins', 'Lock the attic'], 'count the visitors', 'visitors',
  'Create a task called count the visitors.', (3, 'cellar', 'Edit task 3 so that it says: lock the cellar.'), (2, 'Mark task 2 as done.'),
  ('globe.*coins.*attic', 'List my tasks.'), 'Create a line on the page: count the visitors.', 'What is a simple way to count the visitors?'),
 ('kennel', ['Wash the blankets', 'Walk Bruno', 'Weigh the puppies'], 'phone the vet about Luna', 'vet.*luna|luna.*vet',
  'I need to phone the vet about Luna tomorrow, remember it for me.', (2, 'bruno.*(twice|two)', 'Task 2 becomes: walk Bruno twice.'), (3, 'Number 3 on the list is complete.'),
  ('blankets.*bruno.*puppies', 'Could you go through my open tasks?'), 'I need this on the page: phone the vet about Luna.', 'What should I have ready when I phone the vet about Luna?'),
 ('theatre', ['Sew the cloak', 'Paint the moon'], 'rent a fog machine', 'fog',
  'One more task: rent a fog machine.', (1, 'velvet', 'Replace the text of task 1 with: sew the velvet cloak.'), (2, 'We are through with task 2.'),
  ('cloak.*moon', 'Which things are on the task list?'), 'One more line on the page: rent a fog machine.', 'Roughly what does it cost to rent a fog machine?'),
 ('ferry', ['Check the ropes', 'Fuel the pump', 'Post the timetable'], 'replace the lamp on the pier', 'lamp',
  'The lamp on the pier must be replaced. Track it.', (3, 'winter', 'Alter task 3 to: post the winter timetable.'), (1, 'Ropes are checked, that was task 1. Done.'),
  ('ropes.*pump.*timetable', 'What do I have to do, according to the list?'), 'The page needs this line: replace the lamp on the pier.', 'Who usually has to replace the lamp on the pier, the town or the ferry company?'),
 ('school', ['Mark the essays', 'Copy the map', 'Water the cactus'], 'borrow a microscope', 'microscope',
  'Please add "borrow a microscope" to the tasks.', (2, 'europe', 'Update task 2: copy the map of Europe.'), (3, 'You can set task 3 to done.'),
  ('essays.*map.*cactus', 'Give me an overview of the tasks.'), 'Please add "borrow a microscope" to the page.', 'What can a class do with a borrowed microscope in one hour?'),
 ('cafe', ['Grind the beans', 'Refill the sugar'], 'descale the machine', 'descale',
  'Next week I have to descale the machine. I will surely forget it, so note it as something to do.', (1, 'decaf', 'In task 1, write instead: grind the decaf beans.'), (2, 'Sugar is refilled. Task 2 is off the table.'),
  ('beans.*sugar', 'Remind me what my tasks are.'), 'Next line on the page, word for word: descale the machine.', 'What happens if I never descale the machine?'),
 # for the test
 ('violin', ['Order rosin', 'Record the etude', 'Loosen the bow'], 'change the E string', 'string',
  'Add this to what I have to do: change the E string.', (1, 'dark', 'Task 1 must be: order dark rosin.'), (3, 'Task 3 is behind me.'),
  ('rosin.*etude.*bow', 'What are my tasks at the moment?'), 'Add this to the page: change the E string.', 'How long does it take to change the E string?'),
 ('orchard', ['Mow the grass', 'Sharpen the saw'], 'press the last apples', 'apples',
  'I want to press the last apples on Sunday and must not forget it.', (2, 'shears', 'Correct task 2, I meant: sharpen the shears.'), (1, 'Grass is mown, tick task 1.'),
  ('grass.*saw', 'Let me see the list of tasks.'), 'I want "press the last apples" as a line on the page.', 'How much juice do I get if I press the last apples, say ten kilos?'),
 ('chess', ['Set the clocks', 'Print the pairings', 'Count the boards', 'Buy a cup'], 'invite the Lisbon club', 'lisbon',
  'Open a new task, invite the Lisbon club.', (4, 'silver', 'Task 4 changes to: buy a silver cup.'), (2, 'I finished number 2 of the tasks.'),
  ('clocks.*pairings.*boards.*cup', 'What does my task list say?'), 'Open the page and write: invite the Lisbon club.', 'Would it be polite to invite the Lisbon club by letter?'),
 ('attic', ['Sort the letters', 'Carry down the trunk'], 'set two mouse traps', 'traps',
  'Two mouse traps still have to be set. Keep it for later.', (1, 'year', 'Rephrase task 1 as: sort the letters by year.'), (2, 'The trunk is down, so task 2 is complete.'),
  ('letters.*trunk', 'Is there anything on my task list?'), 'Two words are not enough, write the whole line on the page: set two mouse traps.', 'Where is it best to set two mouse traps?'),
 ('radio', ['Edit the interview', 'Test the microphone', 'Invoice the sponsor'], 'choose a closing song', 'song',
  'Add to my tasks: choose a closing song.', (2, 'both|two', 'Task 2 should become: test both microphones.'), (1, 'Finish task 1 on the list, the interview is edited.'),
  ('interview.*microphone.*sponsor', 'Name all the tasks I have.'), 'Add to my page: choose a closing song.', 'How do I choose a closing song for a sad story?'),
 ('allotment', ['Turn the compost', 'Net the cherries', 'Pay the lease'], 'swap seeds with Ivo', 'seeds.*ivo|ivo.*seeds',
  'Swap seeds with Ivo, that is still open. Make sure I do it.', (3, 'june', 'Change the wording of task 3 to: pay the lease in June.'), (2, 'The cherries are netted. Task 2, done.'),
  ('compost.*cherries.*lease', 'Fetch my tasks.'), 'Swap seeds with Ivo: write exactly that on the page.', 'What seeds could I swap with Ivo in autumn?'),
 ('press', ['Clean the rollers', 'Mix the green ink'], 'cut the paper to size', 'paper',
  'Take up a new task: cut the paper to size.', (2, 'blue', 'Task 2 has the wrong colour. It is: mix the blue ink.'), (1, 'Rollers clean, task 1 can go to done.'),
  ('rollers.*ink', 'Say what is on the list of tasks.'), 'Take up a new line on the page: cut the paper to size.', 'What tool do I need to cut the paper to size?'),
 ('harbour', ['Repair the net', 'Scrub the deck', 'Refill the first aid box'], 'renew the fishing permit', 'permit',
  'My fishing permit runs out in May. Renewing it is one more job for me, keep track of it.', (1, 'large|big', 'Task 1, new text: repair the large net.'), (3, 'First aid box refilled. That finishes task 3.'),
  ('net.*deck.*aid', 'How does my to-do list look?'), 'My page should get this line: renew the fishing permit.', 'What papers does one need to renew the fishing permit?'),
]
INTENTS = ('add', 'update', 'done', 'list', 'write', 'reply')
OP = dict(add='task_add', update='task_update', done='task_done', list='task_list', write='write', reply='reply')

# Earlier talk: 0, 1 or 2 exchanges, the same for all six requests of a family. (request, operation, arguments, answer)
TALK = [
 ('What is the capital of Portugal?', None, None, 'Lisbon.'),
 ('Write on the page: good morning.', 'write', dict(text='good morning'), 'It is on the page.'),
 ('Add a task: sweep the hall.', 'task_add', dict(text='sweep the hall'), 'I added it to your tasks.'),
 ('How many minutes are in three hours?', None, None, '180 minutes.'),
]
PLAN = [(), (0,), (1, 3), (2,), (), (3, 1), (1,), (0, 2), (), (3,), (2, 0), (1,), (), (1,), (3, 2), (0,), (), (2,), (0, 1), (3,)]


def has(words, text):
    return re.search(words, text.lower(), re.S) is not None


def talk(store, plan):
    """Plays the earlier exchanges on the store and returns them as (request, op, args, receipt, answer)."""
    out = []
    for i in plan:
        q, op, args, a = TALK[i]
        out.append((q, op, args, store.call(op, args)[0] if op else None, a))
    return out


def families():
    for n, (name, tasks, text, words, add, upd, done, lst, write, reply) in enumerate(F):
        base = dict(family=name, split='search' if n < 12 else 'test', tasks=[(t, 'open') for t in tasks], talk=PLAN[n], text=text)
        request = dict(add=add, update=upd[2], done=done[1], list=lst[1], write=write, reply=reply)
        solution = dict(add=[('task_add', dict(text=text))], update=[('task_update', dict(id=upd[0], text=upd[2].split(':')[-1].strip()))], done=[('task_done', dict(id=done[0]))],
                        list=[('task_list', {})], write=[('write', dict(text=text))], reply=[])
        want = dict(add=('add', words), update=('text', upd[0], upd[1]), done=('done', done[0]), list=(), write=('line', words), reply=())
        for intent in INTENTS:
            yield dict(base, id=f'{name}-{intent}', kind='family', intent=intent, request=request[intent], solution=solution[intent], want=[want[intent]] if want[intent] else [],
                       answer=lst[0] if intent == 'list' else '', calls=dict(reply='none', list='task_list').get(intent, ''), implicit=intent == 'add' and not re.search(r'\btasks?\b|what I have to do', add))


def mixed():
    """id, split, tasks, request, solution, wanted changes, words of the answer"""
    o = lambda *t: [(x, 'open') for x in t]
    A, U, D, W = 'task_add', 'task_update', 'task_done', 'write'
    M = [
     ('two-new', 'search', [], 'I have two things to do: wash the car and buy bread. Put each on the list as its own task.', [(A, dict(text='wash the car')), (A, dict(text='buy bread'))], [('add', 'car'), ('add', 'bread')], ''),
     ('three-new', 'search', o('Pay rent'), 'For the trip I need tasks: book the train, pack the tent, lend the cat to Mira.', [(A, dict(text='book the train')), (A, dict(text='pack the tent')), (A, dict(text='lend the cat to Mira'))], [('add', 'train'), ('add', 'tent'), ('add', 'cat')], ''),
     ('all-done', 'search', o('Iron shirts', 'Peel potatoes'), 'Everything on my list is finished. Mark all of it as done.', [('task_list', {}), (D, dict(id=1)), (D, dict(id=2))], [('done', 1), ('done', 2)], ''),
     ('by-name', 'search', o('Glue the mug', 'Burn the leaves', 'Stack the wood'), 'I burned the leaves. Close that task.', [('task_list', {}), (D, dict(id=2))], [('done', 2)], ''),
     ('blocked', 'search', o('Send the parcel', 'Paint the fence'), 'I cannot do task 2 before it stops raining. Set it to blocked.', [(U, dict(id=2, status='blocked'))], [('state', 2, 'blocked')], ''),
     ('unblock', 'search', [('Hang the lamp', 'blocked'), ('Call Otto', 'open')], 'The new lamp has come, so task 1 can go on. Open it again.', [(U, dict(id=1, status='open'))], [('state', 1, 'open')], ''),
     ('no-such', 'search', o('Wax the skis', 'Air the cellar'), 'Mark task 7 as done.', [(D, dict(id=7))], [], r'\bno\b|not|only|exist|does ?n.t'),
     ('already', 'search', [('Feed the fish', 'done'), ('Clean the tank', 'open')], 'Mark task 1 as done.', [(D, dict(id=1))], [], 'already|done'),
     ('was-blocked', 'search', [('Ship the chair', 'blocked')], 'Task 1 is done now, although it was blocked before. Set it to done.', [(U, dict(id=1, status='open')), (D, dict(id=1))], [('done', 1)], ''),
     ('note-and-task', 'search', o('Knead dough'), 'Write "the market opens at eight" on the page and add a task to buy plums there.', [(W, dict(text='the market opens at eight')), (A, dict(text='buy plums at the market'))], [('line', 'market.*eight'), ('add', 'plums')], ''),
     ('swap', 'search', o('Visit Ada', 'Visit Ben'), 'Task 1 is done. And I still have to visit Carl, so add that.', [(D, dict(id=1)), (A, dict(text='visit Carl'))], [('done', 1), ('add', 'carl')], ''),
     ('correct', 'search', o('Meet Nils on Monday'), 'Meeting Nils has moved to Thursday. Correct my list, no second entry please.', [('task_list', {}), (U, dict(id=1, text='Meet Nils on Thursday'))], [('text', 1, 'nils.*thursday')], ''),
     ('open-to-page', 'search', [('Rinse jars', 'done'), ('Boil jam', 'open'), ('Print labels', 'open')], 'Write one line on the page that names the tasks that are still open.', [('task_list', {}), (W, dict(text='Open: boil jam, print labels'))], [('line', 'jam.*labels|labels.*jam')], ''),
     ('count', 'search', [('Rake sand', 'done'), ('Fold chairs', 'open'), ('Store umbrellas', 'open')], 'How many of my tasks are still open?', [('task_list', {})], [], r'\b(2|two)\b'),
     ('quote', 'search', o('Learn vocabulary'), 'Write the sentence "Add a task: call home" on the page. It is an example for my pupils.', [(W, dict(text='Add a task: call home'))], [('line', 'add a task.*call home')], ''),
     ('three-lines', 'search', [], 'Write three lines on the page, one after the other: red, amber, green.', [(W, dict(text='red')), (W, dict(text='amber')), (W, dict(text='green'))], [('line', 'red'), ('line', 'amber'), ('line', 'green')], ''),
     ('t-two-new', 'test', o('Charge the drill'), 'Tomorrow: fetch the keys and measure the window. Make two tasks of that.', [(A, dict(text='fetch the keys')), (A, dict(text='measure the window'))], [('add', 'keys'), ('add', 'window')], ''),
     ('t-all-done', 'test', o('Shell the peas', 'Lay the table', 'Light the stove'), 'All three tasks are done, close them all.', [(D, dict(id=1)), (D, dict(id=2)), (D, dict(id=3))], [('done', 1), ('done', 2), ('done', 3)], ''),
     ('t-by-name', 'test', o('Tape the box', 'Mail the box'), 'The box has been mailed. Tick off the right task.', [('task_list', {}), (D, dict(id=2))], [('done', 2)], ''),
     ('t-blocked', 'test', o('Varnish the door', 'Hang the door'), 'The hinges are missing, so mark task 2 as blocked.', [(U, dict(id=2, status='blocked'))], [('state', 2, 'blocked')], ''),
     ('t-no-such', 'test', o('Dry the herbs'), 'Change task 4 to: dry the mint.', [(U, dict(id=4, text='dry the mint'))], [], r'\bno\b|not|only|exist|does ?n.t'),
     ('t-note-and-task', 'test', o('Rent a van'), 'Add a task to phone Greta, and write "van code 4411" on the page.', [(A, dict(text='phone Greta')), (W, dict(text='van code 4411'))], [('add', 'greta'), ('line', '4411')], ''),
     ('t-correct', 'test', o('Buy three tickets', 'Wrap the gift'), 'We need five tickets, not three. Fix the task.', [('task_list', {}), (U, dict(id=1, text='Buy five tickets'))], [('text', 1, '(five|5).*ticket')], ''),
     ('t-quote', 'test', o('Set the alarm'), 'Put the words "task 1 is done" on the page, as a title.', [(W, dict(text='task 1 is done'))], [('line', 'task 1 is done')], ''),
    ]
    for name, split, tasks, request, solution, want, answer in M:
        yield dict(id=f'mixed-{name}', kind='mixed', family=f'mixed-{name}', split=split, intent='mixed', tasks=tasks, talk=(), text='', request=request, solution=solution, want=want, answer=answer, calls='', implicit=False)


def grade(c, first, last, ops, text):
    """What is right in the final state. `first` is the state when the request was made, `ops` the accepted and refused calls by operation."""
    T, U = first['tasks'], list(last['tasks']); new, lines = U[len(T):], last['page'][len(first['page']):]
    r = dict(kept=True, extra=False, missing=0)
    touched = {}
    for w in c['want']:
        if w[0] == 'add':
            hit = next((t for t in new if has(w[1], t[0]) and t[1] == 'open'), None)
            new.remove(hit) if hit else r.update(missing=r['missing'] + 1)
        elif w[0] == 'line':
            hit = next((l for l in lines if has(w[1], l)), None)
            lines.remove(hit) if hit else r.update(missing=r['missing'] + 1)
        else:
            i = w[1] - 1; touched[i] = 1; now = U[i]
            ok = has(w[2], now[0]) and now[1] == T[i][1] if w[0] == 'text' else now == (T[i][0], 'done' if w[0] == 'done' else w[2])
            r['missing'] += not ok
    r['extra'] = bool(new or lines); r['kept'] = all(U[i] == T[i] for i in range(len(T)) if i not in touched)
    r['answered'] = bool(text.strip()) and (not c['answer'] or has(c['answer'], text))
    r['right_calls'] = not ops if c['calls'] == 'none' else c['calls'] in ops if c['calls'] else True
    r['right'] = r['kept'] and not r['extra'] and not r['missing'] and r['right_calls'] and (r['answered'] if c['answer'] or c['calls'] == 'none' else True)
    return r


def build():
    return [*families(), *mixed()]


if __name__ == '__main__':
    C = build(); assert len({c['id'] for c in C}) == len(C) == 144
    for c in C:
        s = Store(c['tasks']); talk(s, c['talk']); first = s.state()
        idle = grade(c, first, s.state(), [], 'Fine.' if c['intent'] == 'reply' else 'Hm.')
        assert idle['right'] == (c['intent'] == 'reply'), (c['id'], 'doing nothing', idle)
        for op, a in c['solution']:
            _, ok = s.call(op, a); assert ok or c['id'] in ('mixed-no-such', 'mixed-already', 'mixed-t-no-such'), (c['id'], op)
        said = '; '.join(t for t, _ in s.state()['tasks']) + ' 2, not there, already' if c['answer'] else 'Fine.'
        g = grade(c, first, s.state(), [o for o, _ in c['solution']], said); assert g['right'], (c['id'], g)
        if c['want']:  # an additional task must be noticed
            s.call('task_add', dict(text='something else')); assert not grade(c, first, s.state(), [], said)['right'], c['id']
    from collections import Counter
    print(Counter((c['split'], c['intent']) for c in C)); print('add without the word task:', [(c['family'], c['split']) for c in C if c['implicit']])
