"""tool.py: inside the box. One call of one of Meow's own tools: {name, args, tasks} on stdin, {result, tasks} on stdout. The same code and the same words as in Meow's loop."""
import json, sys
sys.path.insert(0, '/agent')
import meow
q = json.load(sys.stdin); T = {t.name(): t for t in [meow.BashTool(), meow.PythonTool(), meow.WriteTextTool(), meow.FileTool('read_file'), meow.FileTool('edit_file'), meow.TasksTool()]}
T['tasks'].items = [tuple(x) for x in q['tasks']]
try:
    if q['name'] not in T: raise Exception(f"tool {q['name']} not found")
    r = T[q['name']].run(**q['args'])
except Exception as e: r = f'tool failed: {e}'
json.dump(dict(result=r, tasks=T['tasks'].items), sys.stdout)
