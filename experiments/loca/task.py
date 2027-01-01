"""task.py: one LOCA-bench task as upstream builds it: its environment, tools, first message and judge, all theirs. Runs inside box.sh."""
import json, os, shutil, sys, time
from pathlib import Path
sys.path.insert(0, os.environ['LOCA'] + '/up')
def config(load, family, state):
    C = json.loads((Path(os.environ['LOCA']) / f'up/task-configs/final_{load}_set_config.json').read_text())['configurations']; return [c for c in C if c['name'] == family][state]
class Task:
    def __init__(self, load, family, state, folder):
        from inference.run_react import MCPTool, ToolEnvWrapperOpenAI, dynamic_import_class, setup_mcp_servers, suppress_all_output
        c = config(load, family, state); w = Path(folder); a = w / 'agent_workspace'
        for d in (w / 'local_db', a / 'memory'): d.mkdir(parents=True)
        fill = lambda v: v.replace('{task_workspace}', str(w)).replace('{agent_workspace}', str(a)) if isinstance(v, str) else v
        with suppress_all_output(): env = dynamic_import_class(c['env_class'])(**{'task_dir': str(w), **{k: fill(v) for k, v in c['env_params'].items()}})
        reset = env.reset
        def again(*a, **k):
            """What upstream builds has the time of the day in it. So every run gets the one state that was built first, before its tools start."""
            x = reset(*a, **k); saved = Path('/state/t')
            if saved.exists():
                for p in w.iterdir(): shutil.rmtree(p) if p.is_dir() else p.unlink()
                shutil.copytree(saved, w, dirs_exist_ok=True, symlinks=True)
            elif os.access('/state', os.W_OK): shutil.copytree(w, saved, symlinks=True)
            return x
        env.reset = again
        self.tool = MCPTool(setup_mcp_servers(c['mcp_servers'], w, a), validate_on_init=False, execution_timeout=120.0, fix_schema_for_openai=False)
        self.env = ToolEnvWrapperOpenAI(env, tools=[self.tool], max_tool_uses=10 ** 6)
        with suppress_all_output(): _, _, self.prompt, tools = self.env.reset()
        self.tools = tools[0]; names = [t['function']['name'] for t in self.tools]; want = {k for k, v in c['mcp_servers'].items() if v.get('enabled', True)}; self.missing = sorted(s for s in want if not any(n.startswith(s + '_') for n in names))
        if self.missing: raise RuntimeError(f'these tool servers did not start: {self.missing}')   # upstream goes on without them
    def close(self):
        try: self.tool.close()
        except Exception: pass
    def call(self, calls):
        """The answers to one turn's calls [name, arguments], as upstream's wrapper gives them; the verdict of the judge if the task was claimed done."""
        act = dict(type='tool', data=[dict(id=f'c{i}', function=dict(name=n, arguments=a)) for i, (n, a) in enumerate(calls)]); obs, reward, done, _, info = self.env.step_openai(act)
        if 'env_observation' in info: return None, dict(reward=reward, done=bool(done), said=str(info['env_observation'])[-300:])
        out = [x['content'] for x in json.loads(obs)]; return [x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in out], None
    def judge(self):
        _, reward, done, _, _ = r = self.env.step_openai(dict(type='text', data='')); return dict(reward=reward, done=bool(done), said=str(r[0])[-300:])
def typed(tools, name, args):
    """Arguments whose type is a choice of types come as text; one that reads as a type of the choice, and may not be text, becomes that."""
    P = next((t['function']['parameters'].get('properties', {}) for t in tools if t['function']['name'] == name), {}); out = {}; is_ = {'integer': lambda v: isinstance(v, int) and not isinstance(v, bool), 'number': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool), 'boolean': lambda v: isinstance(v, bool), 'array': lambda v: isinstance(v, list), 'object': lambda v: isinstance(v, dict), 'null': lambda v: v is None}
    for k, v in args.items():
        K = [x.get('type') for x in P.get(k, {}).get('anyOf', [])] if 'type' not in P.get(k, {}) else []
        if isinstance(v, str) and K:
            try: w = json.loads(v)
            except ValueError: w = v
            if w is None and 'null' in K or 'string' not in K and any(is_.get(x, lambda _: False)(w) for x in K): v = w
        out[k] = v
    return out
def serve(load, family, state):
    """Lines of JSON: first what the model is given; then {"calls": ..} or {"judge": true}, each with one line back. What upstream prints goes to the log."""
    out = os.fdopen(os.dup(1), 'w'); os.dup2(2, 1); say = lambda d: print(json.dumps(d), file=out, flush=True); t = time.monotonic()
    try: T = Task(load, family, state, '/w/t')
    except Exception as e: return say(dict(failed=f'{type(e).__name__}: {e}'))
    say(dict(load=load, family=family, state=state, seconds=round(time.monotonic() - t, 1), prompt=T.prompt, tools=T.tools))
    for line in sys.stdin:
        q = json.loads(line); t = time.monotonic()
        try:
            if 'judge' in q: say(dict(verdict=T.judge()))
            else: a, v = T.call([(n, typed(T.tools, n, x)) for n, x in q['calls']]); say(dict(answers=a, verdict=v, seconds=round(time.monotonic() - t, 2)))
        except Exception as e: say(dict(failed=f'{type(e).__name__}: {e}'))
    T.close()
if __name__ == '__main__': serve(sys.argv[1], sys.argv[2], int(sys.argv[3])); sys.stdout.flush(); os._exit(0)
