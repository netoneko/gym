"""serve.py: inside the machine, for as long as the run takes. One line of JSON in, one out: a call of one of Meow's tools, a plain command (`sh`), or a file to put there (`put`). Python here is brought along; the machine's own, if it has one, is what the python tool runs."""
import base64, json, os, subprocess, sys
sys.path.insert(0, '/agent'); out = os.fdopen(os.dup(1), 'w'); os.dup2(2, 1); asked = os.fdopen(os.dup(0)); os.dup2(os.open('/dev/null', os.O_RDONLY), 0)   # a command that reads gets nothing, and not our next line
import meow, net
own = json.loads(os.environ['MACHINE_ENV']); py = next((p for p in ('/usr/local/bin/python3', '/usr/bin/python3') if os.path.exists(p)), None)
net.inside('/link/s')
for c in (meow.BashTool, ): c.env = lambda self: own
T = {t.name(): t for t in [meow.BashTool(), meow.PythonTool(), meow.WriteTextTool(), meow.FileTool('read_file'), meow.FileTool('edit_file'), meow.TasksTool()]}; T['python']._shell = py
for l in asked:
    q = json.loads(l); r = ''
    try:
        if 'sh' in q: p = subprocess.run(['timeout', '-k', '5', str(q['limit']), '/bin/bash', '-c', q['sh']], stdin=subprocess.DEVNULL, stdout=open('/tmp/.sh', 'wb'), stderr=subprocess.STDOUT, env=own); r = [p.returncode, open('/tmp/.sh', errors='replace').read()[-6000:]]; os.remove('/tmp/.sh')
        elif 'put' in q: os.makedirs(os.path.dirname(q['put']), exist_ok=True); open(q['put'], 'wb').write(base64.b64decode(q['data'])); os.chmod(q['put'], 0o755)
        else:
            T['tasks'].items = [tuple(x) for x in q['tasks']]
            for t in ('bash', 'python'): T[t]._seconds = q['limit']; T[t]._limit = ['timeout', '-k', '2', str(q['limit'])]
            if q['name'] not in T: raise Exception(f"tool {q['name']} not found")
            if q['name'] == 'python' and not py: py = next((p for p in ('/usr/local/bin/python3', '/usr/bin/python3') if os.path.exists(p)), None); T['python']._shell = py
            r = 'python3 is not installed on this machine\nExit status: 127' if q['name'] == 'python' and not py else T[q['name']].run(**q['args'])
    except Exception as e: r = f'tool failed: {e}'
    print(json.dumps(dict(result=r, tasks=T['tasks'].items)), file=out, flush=True)
