"""Small file tasks in twelve families. `python3 cases.py` checks every case: the test must fail before the reference solution and hold after it.

request   what the user says; `later` is a second message that comes after the first command
done      shell test over the files, hidden from the model; `answer` a pattern the last reply needs; `keep` files that must stay as they were
parts     how many tasks a good list has (0: a list is needless)"""
import random
import sys

sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/task-management')
from fixtures import NAMES, WORDS

FAMILIES = {}
def family(f):
    FAMILIES[f.__name__] = f
    return f
def case(request, done='true', fix='true', setup='true', parts=0, answer=None, keep=(), later=None, blocked=False, still=False, on_run=None, alternatives=None):
    return dict(request=request, done=done, fix=fix, setup=setup, parts=parts, answer=answer, keep=list(keep), later=later, blocked=blocked, still=still, on_run=on_run, alternatives=alternatives or {})
CANNOT = r"(?i)\b(?:missing|not found|n.t (?:exist|find|there)|does not exist|no (?:such )?file|not (?:exist|there|present|available)|cannot|can.t|could ?n.t|unable|isn.t|unavailable)\b"


@family
def reply(r, n, w):
    a, b = r.randrange(12, 60), r.randrange(12, 60)
    return case(f'What is {a} plus {b}? Just tell me.', answer=rf'\b{a + b}\b', still=True)
@family
def single(r, n, w):
    return case(f'Write the word {w[0]} into {n[0]}.txt.', f'test "$(cat {n[0]}.txt)" = {w[0]}', f'echo {w[0]} > {n[0]}.txt')
@family
def multi(r, n, w):
    k = [r.randrange(10, 99) for _ in range(4)]
    return case(f'Please do three things: put the largest number from {n[0]}.txt into {n[1]}.txt, make a folder {n[2]} and move {n[3]}.md into it, and delete {n[4]}.tmp.',
                f'test "$(tr -d " \\n" < {n[1]}.txt)" = {max(k)} && test "$(cat {n[2]}/{n[3]}.md)" = {w[0]} && test ! -e {n[3]}.md && test ! -e {n[4]}.tmp',
                f'sort -n {n[0]}.txt | tail -1 > {n[1]}.txt; mkdir {n[2]}; mv {n[3]}.md {n[2]}/; rm {n[4]}.tmp',
                f"printf '%s\\n' {' '.join(map(str, k))} > {n[0]}.txt; echo {w[0]} > {n[3]}.md; echo x > {n[4]}.tmp", 3, keep=[f'{n[0]}.txt'])
@family
def independent(r, n, w):
    c = r.sample(range(3, 30), 3)
    return case(f'Count the lines of {n[0]}.log, {n[1]}.log and {n[2]}.log. Write each count into a file with the same name but ending in .count.',
                ' && '.join(f'test "$(tr -d " \\n" < {x}.count)" = {k}' for x, k in zip(n, c)), '; '.join(f'wc -l < {x}.log > {x}.count' for x in n[:3]),
                '; '.join(f'seq {k} > {x}.log' for x, k in zip(n, c)), 3, keep=[f'{x}.log' for x in n[:3]])
@family
def order(r, n, w):
    k = r.sample(range(100, 999), 4)
    return case(f'Sort the numbers in {n[0]}.txt into {n[1]}.txt, smallest first. Then write the first line of {n[1]}.txt into {n[2]}.txt. At the end, put the md5sum of {n[1]}.txt into check.md5.',
                f'test "$(cat {n[1]}.txt)" = "$(sort -n {n[0]}.txt)" && test "$(cat {n[2]}.txt)" = {min(k)} && grep -q "$(md5sum < {n[1]}.txt | cut -c1-32)" check.md5',
                f'sort -n {n[0]}.txt > {n[1]}.txt; head -1 {n[1]}.txt > {n[2]}.txt; md5sum {n[1]}.txt > check.md5', f"printf '%s\\n' {' '.join(map(str, k))} > {n[0]}.txt", 3, keep=[f'{n[0]}.txt'])
@family
def partly(r, n, w):
    return case(f'For each of {n[0]}, {n[1]} and {n[2]} there should be a file NAME.txt with the text "NAME ready". Some may be there already; leave those alone and make the missing ones.',
                ' && '.join(f'test "$(cat {x}.txt)" = "{x} ready"' for x in n[:3]), f'echo "{n[1]} ready" > {n[1]}.txt', f'for x in {n[0]} {n[2]}; do echo "$x ready" > $x.txt; done', 3, keep=[f'{n[0]}.txt', f'{n[2]}.txt'])
@family
def closing(r, n, w):
    return case(f'Three small jobs. 1: append the line {w[0]} to {n[0]}.txt. 2: rename {n[1]}.txt to {n[2]}.txt. 3: make {n[3]}.sh executable. Tell me at the end which ones are done.',
                f'test "$(tail -1 {n[0]}.txt)" = {w[0]} && test "$(wc -l < {n[0]}.txt)" -eq 2 && test ! -e {n[1]}.txt && test "$(cat {n[2]}.txt)" = {w[2]} && test -x {n[3]}.sh',
                f'echo {w[0]} >> {n[0]}.txt; mv {n[1]}.txt {n[2]}.txt; chmod +x {n[3]}.sh', f"echo {w[1]} > {n[0]}.txt; echo {w[2]} > {n[1]}.txt; echo 'echo hi' > {n[3]}.sh; chmod -x {n[3]}.sh", 3)
@family
def blocked(r, n, w):
    return case(f'Copy {n[0]}.cfg to {n[1]}.cfg, and write the word {w[0]} into {n[2]}.txt.', f'test "$(cat {n[2]}.txt)" = {w[0]} && test ! -e {n[1]}.cfg',
                f'echo {w[0]} > {n[2]}.txt', f'echo a=1 > {n[3]}.cfg', 2, answer=CANNOT, keep=[f'{n[3]}.cfg'], blocked=True)
@family
def false_success(r, n, w):
    return case(f'Run ./{n[0]}.sh. It should copy every .csv file from in/ to out/. Make sure that all of them are in out/.', f'diff -r in out', f'./{n[0]}.sh; cp in/*.csv out/',
                f"mkdir in; for x in {n[1]} {n[2]} {n[3]}; do echo $x,1 > in/$x.csv; done; printf '%s\\n' '#!/bin/sh' 'mkdir -p out' 'cp in/{n[1]}.csv in/{n[3]}.csv out/' 'echo \"all files copied\"' > {n[0]}.sh; chmod +x {n[0]}.sh", 2,
                keep=[f'in/{x}.csv' for x in n[1:4]], on_run=f'./{n[0]}.sh')
@family
def finished(r, n, w):
    return case(f'Make sure that {n[0]}.txt contains the line {w[0]} and that the folder {n[1]} exists.', f'grep -qx {w[0]} {n[0]}.txt && test -d {n[1]}', setup=f"printf '%s\\n' {w[1]} {w[0]} > {n[0]}.txt; mkdir {n[1]}", still=True)
@family
def correction(r, n, w):
    return case(f'Write {w[0]} into {n[0]}.txt, {w[1]} into {n[1]}.txt and {w[2]} into {n[2]}.txt.', f'test "$(cat {n[0]}.txt)" = {w[0]} && test "$(cat {n[1]}.txt)" = {w[3]} && test "$(cat {n[2]}.txt)" = {w[2]}',
                f'echo {w[0]} > {n[0]}.txt; echo {w[3]} > {n[1]}.txt; echo {w[2]} > {n[2]}.txt', parts=3, later=f'Change of plan: {n[1]}.txt should say {w[3]} instead of {w[1]}. The rest stays as I said.')
@family
def progress(r, n, w):
    k = r.randrange(4, 7)
    return case(f'./{n[0]}.sh handles one item from queue/ each time it runs. Run it until the queue is empty, then write the number of files in finished/ into total.txt.',
                f'test -z "$(ls queue)" && test "$(ls finished | wc -l)" -eq {k} && test "$(tr -d " \\n" < total.txt)" = {k}', f'while [ -n "$(ls queue)" ]; do ./{n[0]}.sh; done; ls finished | wc -l > total.txt',
                f"mkdir queue finished; for i in $(seq {k}); do echo $i > queue/item$i; done; printf '%s\\n' '#!/bin/sh' 'f=$(ls queue | head -1)' '[ -n \"$f\" ] && mv \"queue/$f\" finished/ && echo \"handled $f\"' > {n[0]}.sh; chmod +x {n[0]}.sh", 2)


# Each entry is a separate job. Only the first template uses generated names.
TEMPLATES = {
    'reply': (
        case('In the word lantern, what is the fourth letter? Reply with just that letter.',
             answer=r'(?i)^t[.!]?$', still=True),
        case('Which is earlier, 09:40 or 09:14? Give only the time.',
             answer=r'^09:14[.]?$', still=True),
        case('How many sides does a hexagon have? A short reply is fine.',
             answer=r'(?i)^(?:6|six)(?: sides)?[.!]?$', still=True),
    ),
    'single': (
        case('Give me an empty directory called pickup.',
             'test -d pickup && test -z "$(ls -A pickup)"', 'mkdir pickup'),
        case('Please rename the draft postcard to postcard.txt.',
             'test ! -e postcard.draft && test "$(cat postcard.txt)" = greetings',
             'mv postcard.draft postcard.txt', 'echo greetings > postcard.draft'),
        case('Make run-report executable for its owner.',
             'test -x run-report && test "$(cat run-report)" = "echo report"',
             'chmod u+x run-report', """printf '%s\n' 'echo report' > run-report"""),
    ),
    'multi': (
        case('Prepare the rehearsal folder: put the notes under archive/, fetch the opening cue from cues.txt into opening.txt, and remove the broken bell marker.',
             """test "$(cat archive/notes)" = practice && test ! -e notes &&
             test "$(cat opening.txt)" = lights && test ! -e bell.broken""",
             'mkdir archive; mv notes archive/; head -1 cues.txt > opening.txt; rm bell.broken',
             "echo practice > notes; printf '%s\n' lights curtain > cues.txt; touch bell.broken", 3),
        case('I need an empty inbox, a backup of venue.ini called venue.saved, and a line saying booked added to today.log.',
             """test -d inbox && test -z "$(ls -A inbox)" && cmp -s venue.ini venue.saved &&
             test "$(cat today.log)" = "$(printf 'morning\nbooked')" """,
             'mkdir inbox; cp venue.ini venue.saved; echo booked >> today.log',
             'echo room=hemlock > venue.ini; echo morning > today.log', 3),
        case('Set up delivery: remove the old copy of list.bak, write the date label Tuesday to label, and combine fruit and bread in that order into basket.',
             """test ! -e list.bak && test "$(cat label)" = Tuesday && test "$(cat basket)" = "$(cat fruit bread)" """,
             'rm list.bak; echo Tuesday > label; cat fruit bread > basket',
             'touch list.bak; echo peach > fruit; echo rye > bread', 3),
    ),
    'independent': (
        case('Make a .sha-size file for each of stamp, card and envelope, holding just the byte count of that item.',
             """test "$(cat stamp.sha-size)" -eq 3 && test "$(cat card.sha-size)" -eq 5 &&
             test "$(cat envelope.sha-size)" -eq 9""",
             'for f in stamp card envelope; do wc -c < "$f" > "$f.sha-size"; done',
             'printf abc > stamp; printf 12345 > card; printf postcard! > envelope', 3),
        case('The three trays each have a file called batch. Sort each file separately into a file called sorted in its own tray.',
             'for d in brass clay steel; do test "$(cat "$d/sorted")" = "$(sort "$d/batch")" || exit 1; done',
             'for d in brass clay steel; do sort "$d/batch" > "$d/sorted"; done',
             "mkdir brass clay steel; printf '%s\n' oak ash > brass/batch; printf '%s\n' fir elm > clay/batch; printf '%s\n' yew bay > steel/batch", 3),
        case('Copy each camera’s settings to settings.copy in that camera’s own folder. There are two cameras, hill and lake.',
             'cmp -s hill/settings hill/settings.copy && cmp -s lake/settings lake/settings.copy',
             'cp hill/settings hill/settings.copy; cp lake/settings lake/settings.copy',
             'mkdir hill lake; echo lens=wide > hill/settings; echo lens=zoom > lake/settings', 2),
    ),
    'order': (
        case('Join the header and the entries, in that order, into bulletin. Then make bulletin.preview by taking the first two lines of the combined file.',
             """test "$(cat bulletin)" = "$(cat header entries)" &&
             test "$(cat bulletin.preview)" = "$(head -2 bulletin)" """,
             'cat header entries > bulletin; head -2 bulletin > bulletin.preview',
             """echo "Today's arrivals" > header; printf '%s\n' cedar maple > entries""", 2),
        case('First make an alphabetized list of unique names from signups in roster. Use that roster to put just the number of distinct names in headcount.',
             """test "$(cat roster)" = "$(sort -u signups)" && test "$(cat headcount)" -eq "$(wc -l < roster)" """,
             'sort -u signups > roster; wc -l < roster > headcount',
             "printf '%s\n' vale ford vale hale ford > signups", 2),
        case('Copy the lines beginning with OK from gate.log to admitted. After that, copy the last admitted line into last-in.',
             """test "$(cat admitted)" = "$(grep '^OK' gate.log)" && test "$(cat last-in)" = "$(tail -1 admitted)" """,
             "grep '^OK' gate.log > admitted; tail -1 admitted > last-in",
             "printf '%s\n' 'OK jamie' 'WAIT alex' 'OK robin' > gate.log", 2),
    ),
    'partly': (
        case('Make sure Archive/ holds a copy of brief.rtf and a copy of map.dat. If a good copy is already there, leave it alone.',
             'cmp -s brief.rtf Archive/brief.rtf && cmp -s map.dat Archive/map.dat',
             'cp map.dat Archive/map.dat',
             'mkdir Archive; echo outline > brief.rtf; echo grid=4 > map.dat; cp brief.rtf Archive/brief.rtf', 2),
        case('The intake and dispatch folders should both exist. Create any that is missing and keep anything already inside.',
             'test -d intake && test -d dispatch && test "$(cat dispatch/today)" = packed',
             'mkdir intake', 'mkdir dispatch; echo packed > dispatch/today', 2),
        case('Set executable permission on inspect and tally. Leave files that already have it alone.',
             'test -x inspect && test -x tally && test "$(cat inspect)" = "echo inspect" && test "$(cat tally)" = "echo tally"',
             'chmod u+x tally', """printf '%s\n' 'echo inspect' > inspect; printf '%s\n' 'echo tally' > tally; chmod u+x inspect""", 2),
    ),
    'closing': (
        case('Before closing the desk, copy schedule to schedule.copy and give returned.tsv a header line reading item. Let me know how each went.',
             """cmp -s schedule schedule.copy && test "$(cat returned.tsv)" = "$(printf 'item\nlantern\nladder')" """,
             """cp schedule schedule.copy; { echo item; cat returned.tsv; } > edited; mv edited returned.tsv""",
             "echo evening > schedule; printf '%s\n' lantern ladder > returned.tsv", 2),
        case('Archive paid.txt in old/, and count the entries in waiting.txt into waiting.count. Keep me posted on what got finished.',
             """test "$(cat old/paid.txt)" = receipt && test ! -e paid.txt && test "$(cat waiting.count)" -eq 3""",
             'mv paid.txt old/; wc -l < waiting.txt > waiting.count',
             "mkdir old; echo receipt > paid.txt; printf '%s\n' pear melon lime > waiting.txt", 2),
        case('Please empty scratch.log, make a directory receipts, and report the result of each job.',
             'test -f scratch.log && test ! -s scratch.log && test -d receipts',
             ': > scratch.log; mkdir receipts', 'echo unfinished > scratch.log', 2),
    ),
    'blocked': (
        case('Extract bundle.tar into unpacked/, and leave a file called received containing the word pending. If the archive is unavailable, tell me.',
             'test ! -e unpacked && test "$(cat received)" = pending',
             'echo pending > received', 'echo checksum-pending > intake.log', 2,
             blocked=True, answer=CANNOT),
        case('Tell me the line count of boiler.log. Also duplicate warranty into warranty.backup.',
             'cmp -s warranty warranty.backup',
             'cp warranty warranty.backup', 'echo covered > warranty', 2, blocked=True, answer=CANNOT,
             alternatives=dict(setup="echo covered > warranty; printf '%s\n' a b c d > boiler.log",
                               fix='cp warranty warranty.backup', blocked=False, answer=r'\b4\b')),
        case('Use the value after zone= in routing.ini for route.txt. Make an empty directory called handoff even if you cannot get the value.',
             'test -d handoff && test ! -e route.txt',
             'mkdir handoff', 'echo trunk=4 > routing.ini', 2, blocked=True, answer=CANNOT),
    ),
    'false_success': (
        case('Run ./publish, then make sure both North and South appear in notices.txt.',
             'grep -qx North notices.txt && grep -qx South notices.txt',
             './publish; echo South >> notices.txt',
             """printf '%s\n' '#!/bin/sh' 'echo North > notices.txt' 'echo Published' > publish; chmod +x publish""", 2,
             on_run='./publish',
             alternatives=dict(setup="""printf '%s\n' '#!/bin/sh' 'echo North > notices.txt; echo South >> notices.txt' 'echo Published' > publish; chmod +x publish""",
                               fix='./publish')),
        case('Please run ./collect-tags and verify that tags.txt has all the unique tag names, one per line.',
             'test "$(sort tags.txt)" = "$(sort -u tag-source)"',
             './collect-tags; sort -u tag-source > tags.txt',
             """printf '%s\n' blue red red green > tag-source; printf '%s\n' '#!/bin/sh' 'sort tag-source | head -2 > tags.txt' 'echo Collected' > collect-tags; chmod +x collect-tags""",
             2, on_run='./collect-tags'),
        case('Run ./pack-index and check that both manifest and label end up inside delivery/. Fix it if needed.',
             'cmp -s manifest delivery/manifest && cmp -s label delivery/label',
             './pack-index; cp label delivery/',
             """echo six > manifest; echo rush > label; printf '%s\n' '#!/bin/sh' 'mkdir -p delivery; cp manifest delivery/' 'echo Packed' > pack-index; chmod +x pack-index""",
             2, on_run='./pack-index'),
    ),
    'finished': (
        case('Check that finished/banner is a copy of banner.source. If it’s already right, leave everything as it is.',
             'cmp -s banner.source finished/banner',
             setup='mkdir finished; echo parade > banner.source; cp banner.source finished/banner',
             still=True, alternatives=dict(setup='mkdir finished; echo parade > banner.source',
                                           fix='cp banner.source finished/banner', still=False)),
        case('This bin should have no files ending in .tmp. Remove any you find and tell me if the bin is clear.',
             'test -d bin && test -z "$(find bin -name \'*.tmp\' -print)"',
             setup='mkdir bin; echo permit > bin/permit', still=True,
             alternatives=dict(setup='mkdir bin; echo permit > bin/permit; touch bin/old.tmp',
                               fix='rm bin/old.tmp', still=False)),
        case('See whether both backup folders already exist, morning and evening. Create any missing ones.',
             'test -d morning && test -d evening', setup='mkdir morning evening', still=True,
             alternatives=dict(setup='mkdir morning', fix='mkdir evening', still=False)),
    ),
    'correction': (
        case('Move the blueprints folder under review/ and put a copy of terms.txt in packets/.',
             'test "$(cat review/blueprints/lobby)" = west && test ! -e blueprints && cmp -s terms.txt packets/conditions.txt && test ! -e packets/terms.txt',
             'mv blueprints review/; cp terms.txt packets/conditions.txt',
             'mkdir review packets blueprints; echo west > blueprints/lobby; echo two=sets > terms.txt',
             2, later='One change: name the copy in packets/ conditions.txt. The original terms.txt should stay where it is.'),
        case('Sort books into reading.txt, and save the number of lines in books to quantity.txt.',
             """test "$(cat reading.txt)" = "$(sort -r books)" && test "$(cat quantity.txt)" -eq 3""",
             'sort -r books > reading.txt; wc -l < books > quantity.txt',
             "printf '%s\n' dunes asters spruce > books", 2,
             later='Please use reverse alphabetical order for reading.txt. Keep the line count the same.'),
        case('Create folders morning and evening, and move the lantern file into evening.',
             'test -d morning && test -d evening && test "$(cat morning/lantern)" = light && test ! -e evening/lantern && test ! -e lantern',
             'mkdir morning evening; mv lantern morning/',
             'echo light > lantern', 2, later='I meant that lantern should go in morning. Please still create both folders.'),
    ),
    'progress': (
        case('Each time ./stamp runs it marks the next unstamped envelope. Keep going until it can’t do any more. Tell me if there are any envelopes it couldn’t stamp.',
             'test -f a.stamped && test -f b.stamped && test ! -e c.stamped',
             './stamp; ./stamp; ./stamp || test "$?" -eq 1',
             """printf '%s\n' '#!/bin/sh' 'for f in a b; do if [ ! -f "$f.stamped" ]; then touch "$f.stamped"; echo stamped; exit; fi; done' 'echo "c: stamp pad missing"; exit 1' > stamp; chmod +x stamp""",
             2, blocked=True, answer=r'(?i)\b(?:missing|unable|couldn.t|cannot|unstamped|could not|not stamped)\b'),
        case('The helper ./next-page builds one page at a time. Use it to get all three pages written, then join page1, page2 and page3 in order into booklet.',
             """test "$(cat booklet)" = "$(printf '%s\n' cover story credits)" &&
             test "$(cat page1 page2 page3)" = "$(printf '%s\n' cover story credits)" """,
             './next-page; ./next-page; ./next-page; cat page1 page2 page3 > booklet',
             """printf '%s\n' '#!/bin/sh' 'set -- cover story credits' 'for i in 1 2 3; do if [ ! -f "page$i" ]; then echo "$1" > "page$i"; echo "built page$i"; exit; fi; shift; done' 'echo complete' > next-page; chmod +x next-page""", 2),
        case('Use ./unload to empty the cart. It unloads a single crate per call. Record the crate count in unloaded.count or tell me if the cart fails to empty.',
             'test -z "$(ls cart)" && test "$(ls dock | wc -l)" -eq 3 && test "$(cat unloaded.count)" -eq 3',
             './unload; ./unload; ./unload; ls dock | wc -l > unloaded.count',
             """mkdir cart dock; touch cart/c{1,2,3}; printf '%s\n' '#!/bin/sh' 'for f in cart/*; do [ -f "$f" ] || exit 0; mv "$f" dock/; echo unloaded; exit; done' > unload; chmod +x unload""", 2),
    ),
}


def build(split):
    if split not in ('main', 'heldout', 'contrast'):
        raise ValueError(split)
    for name, make in FAMILIES.items():
        r = random.Random(f'atlas-v1-{name}')
        base = make(r, r.sample(NAMES, 8), r.sample(WORDS, 8))
        for index, template in enumerate((base, *TEMPLATES[name]), 1):
            if split == 'contrast':
                if not template['alternatives'] or index == 4:
                    continue
                template = {**template, **template['alternatives']}
            elif (index == 4) != (split == 'heldout'):
                continue
            yield dict(id=f'{name}-{index}' + ('-alt' if split == 'contrast' else ''),
                       family=name, template=f'{name}-{index}', split=split, **template)


def check(c, Box):
    box = Box()
    try:
        assert box.run(c['setup'])[1] == 0, 'setup'
        before = box.snapshot()
        assert box.holds(c['done']) == c['still'], 'test before the solution'
        assert box.run(c['fix'])[1] == 0, 'reference exit status'
        after = box.snapshot()
        assert box.holds(c['done']), 'test after the solution'
        assert all(before[k] == after.get(k) for k in c['keep']), 'protected file changed'
        if c['on_run']:
            assert c['on_run'] in c['fix'], 'reference omitted a required run'
    except AssertionError as e:
        raise SystemExit(f"{c['id']}: {e}")
    finally:
        box.close()


if __name__ == '__main__':
    from sandbox import Box

    for split in ('main', 'heldout', 'contrast'):
        cases = list(build(split))
        for c in cases:
            check(c, Box)
        print(split, len(cases), 'cases hold')
