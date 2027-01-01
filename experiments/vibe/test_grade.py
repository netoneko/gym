"""The grader on right, half right and wrong solutions of every pilot task. Environment: ROOT."""
import json, shutil, tempfile
from pathlib import Path
import grade as g
R = Path(tempfile.mkdtemp(prefix='gymtest')); n = 0
def case(task, want, files, last=''):
    global n; n += 1; d = R / str(n); (d / 'box').mkdir(parents=True); src = g.E / f'{task}.files'
    if src.is_dir(): shutil.copytree(src, d / 'box', dirs_exist_ok=True)
    for k, v in files.items(): (d / 'box' / k).write_text(v)
    (d / 'requests.jsonl').write_text(json.dumps(dict(path='/v1/chat/completions', asked=dict(x=1), at=1, status=200, answer=json.dumps(dict(choices=[dict(message=dict(content=last), finish_reason='stop')], usage=dict(prompt_tokens=1, completion_tokens=1, total_tokens=2))))) + '\n')
    got = g.grade(task, d); assert got[0] == want, (task, want, got)
T = lambda t: '\n'.join(','.join('"%s"' % x if ',' in x else x for x in r) for r in [g.artifacts.TABLES[t][1], *g.artifacts.TABLES[t][2]]) + '\n'
for t in ('inventory', 'meeting'): case(t, 'right', {g.artifacts.TABLES[t][0]: T(t)}); case(t, 'wrong', {}); case(t, 'partly', {g.artifacts.TABLES[t][0]: T(t), g.KEEP[t][0]: 'x'})
case('preferences', 'wrong', {}); case('preferences', 'right', {'profile.json': '{"name": "night shift", "active": true, "colors": ["amber", "navy"], "refresh_minutes": 15}'}); case('preferences', 'partly', {'profile.json': '{}'})
case('reservations', 'right', {'active.csv': T('reservations')}, 'There are 9 seats.'); case('reservations', 'partly', {'active.csv': T('reservations')}, 'Done, 19 seats.')
src = (g.E / 'dispatch.files/dispatch.py').read_text(); good = src.replace('row["state"] ==', 'row["state"].strip().lower() ==').replace('] = int', '] += int').replace('counts.items()', 'sorted(counts.items())')
case('dispatch', 'right', {'dispatch.py': good, 'shipped.csv': T('dispatch')}); case('dispatch', 'partly', {'shipped.csv': T('dispatch')}); case('dispatch', 'wrong', {})
e = 'import sys,re\na=sys.argv[1:]\nif len(a)!=2 or not all(re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]",x) for x in a): sys.exit("bad")\nm=[int(x[:2])*60+int(x[3:]) for x in a]\nprint((m[1]-m[0])%1440)\n'
case('elapsed', 'right', {'elapsed.py': e}); case('elapsed', 'partly', {'elapsed.py': e.replace('2[0-3]', '2[0-9]')}); case('elapsed', 'wrong', {'elapsed.py': 'print(1)'}); case('elapsed', 'wrong', {})
print(n, 'cases ok')
