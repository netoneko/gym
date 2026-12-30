"""Can the model do single requirements of Dask 2023.6.0 -> 2023.6.1 at all, with a large context and no compaction?  feasible.py WORK OUT PR ...

Derived from CompactionBench's description and SWE-EVO's data (MIT), not the official benchmark. WORK holds dask-base (853a6b0d), denv, pythons and dask-2023.6.1.json.
Every requirement starts from the untouched base. The box has no network, no history and no target tests; one socket leads to the model.
Graded outside its sight: its changes to test files are thrown away, the release's tests are put in, the requirement's tests must pass and none that passed in the same file may fail.
"""
import json, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path

HERE, PORT = Path(__file__).resolve().parent, 8091
SYSTEM = ('You are a programmer working on your own in the source tree of the Python library Dask, version 2023.6.0. The current directory is its root. There is no internet access.\n\nTools:\n'
          '- bash runs a command non-interactively and returns its output and exit status.\n- python runs Python source.\n- write_text writes a file exactly as given.\n\nWork like this:\n- Find the code concerned before changing it. Keep outputs small: use grep -n and sed -n.\n'
          '- Change the library itself. Try your change with a short script and run the existing tests of that part: python -m pytest -q -x FILE -k WORD.\n- Stop when it is done and checked, and reply with one short paragraph.')
SETTINGS = dict(MEOW_TOOLS='bash+python+write', MEOW_THINK='any:512', MEOW_MAX_REQUESTS='80', MEOW_TOOL_TIMEOUT='120', MEOW_TOOL_MAX_CHARS='4000', MEOW_COMPACT_AT='0', MEOW_SYNTAX_RETRIES='80', MEOW_ASKS='0')
LIMIT = 900


def box(work, tree, command, extra=(), env={}, seconds=600, stdin=None, out=sp.DEVNULL):
    base = ['bwrap', '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin', '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64', *(x for f in ('passwd', 'hosts', 'nsswitch.conf', 'ld.so.cache', 'alternatives') for x in ('--ro-bind', f'/etc/{f}', f'/etc/{f}')),
            '--ro-bind', f'{work}/pythons', f'{work}/pythons', '--ro-bind', f'{work}/denv', f'{work}/denv', '--bind', str(tree), '/dask', '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp', '--unshare-all', '--die-with-parent', '--chdir', '/dask', '--clearenv']
    env = dict(PATH=f'{work}/denv/bin:/usr/bin:/bin', HOME='/tmp', PYTHONPATH='/dask', OPENBLAS_NUM_THREADS='1', **env)
    return sp.run(['nice', '-n', '19', *base, *extra, *(x for k, v in env.items() for x in ('--setenv', k, v)), 'bash', '-c', command], timeout=seconds, stdin=stdin, stdout=out, stderr=sp.STDOUT)


def passed(work, tree, tests, log):
    with open(log, 'w') as f:
        box(work, tree, f'python -m pytest --continue-on-collection-errors -n4 -rA -q --color=no -p no:cacheprovider {tests}', out=f)
    return set(re.findall(r'^(?:PASSED|XPASS|XFAIL) (\S.*?)(?: - .*)?$', Path(log).read_text(), re.M))


def reference(work, tree, tests):
    """What passes before the release and in it: measured once."""
    log = work / 'reference' / f'{tree}-{Path(tests).stem}.log'
    if not log.exists():
        log.parent.mkdir(exist_ok=True)
        passed(work, work / tree, tests, log.with_suffix('.part'))
        log.with_suffix('.part').rename(log)
    return set(re.findall(r'^(?:PASSED|XPASS|XFAIL) (\S.*?)(?: - .*)?$', log.read_text(), re.M))


def patch(tree, text):
    sp.run(['git', 'apply', '--whitespace=nowarn', '-'], cwd=tree, input=text.rstrip('\n').encode() + b'\n', check=True, env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(Path(tree).parent)))


def fresh(work, to):
    shutil.copytree(work / 'dask-base', to, symlinks=True, ignore=shutil.ignore_patterns('.git', '__pycache__', '.pytest_cache'))


def grade(work, tree, item, data, out):
    """The agent's library with the release's tests."""
    judge = out / 'judge'
    fresh(work, judge)
    for source in (p for kind in ('*.py', '*.yaml') for p in (Path(tree) / 'dask').rglob(kind)):
        name = source.relative_to(tree)
        if 'tests' not in name.parts and name.name != 'conftest.py':
            (judge / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, judge / name)
    for name in [p.relative_to(work / 'dask-base') for p in (work / 'dask-base' / 'dask').rglob('*.py')]:
        if not (Path(tree) / name).exists() and 'tests' not in name.parts:
            (judge / name).unlink()
    patch(judge, data['test_patch'])
    now = passed(work, judge, item['tests'], out / 'judge.log')
    before, gold = (reference(work, tree, item['tests']) for tree in ('t-base', 't-gold'))
    want = {t for t in gold - before if t.split('::')[-1].split('[')[0] in item['targets']}
    result = dict(target_passed=len(want & now), target=len(want), broken=sorted((before & gold) - now)[:20], broken_count=len((before & gold) - now))
    shutil.rmtree(judge)
    return result


def main():
    work, out = Path(sys.argv[1]), Path(sys.argv[2])
    data = json.loads((work / 'dask-2023.6.1.json').read_text())
    items = {str(i['pr']): i for i in json.loads((HERE / 'requirements.json').read_text())}
    for name in sys.argv[3:]:
        item, dest = items[name.split('.')[0]], out / name
        if (dest / 'result.json').exists():
            continue
        shutil.rmtree(dest, ignore_errors=True)
        agent = dest / 'agent'
        agent.mkdir(parents=True)
        fresh(work, dest / 'tree')
        for f in ('meow.py', 'automaton.py', 'pyimports.py'):
            shutil.copy(HERE.parents[1] / 'tbench' / f, agent)
        shutil.copy(HERE / 'bridge.py', agent)
        (agent / 'system.txt').write_text(SYSTEM)
        (agent / 'request.txt').write_text(f"Make this change, taken from the changelog of the next release: {item['text']}\n")
        door = sp.Popen([sys.executable, str(HERE / 'bridge.py'), 'out', str(agent / 'door'), str(PORT)])
        env = dict(SETTINGS, OPENAI_API_KEY='none', OPENAI_HOST=f'http://127.0.0.1:{PORT}', OPENAI_BASE_PATH='v1/chat/completions', OPENAI_MODEL='local', MEOW_SYSTEM='/agent/system.txt', MEOW_LOG='/agent/turns.jsonl', PYTHONWARNINGS='ignore')
        start = time.time()
        with open(dest / 'text.txt', 'w') as f:
            box(work, dest / 'tree', f'/usr/bin/python3 /agent/bridge.py in /agent/door {PORT} & sleep 1; timeout {LIMIT} /usr/bin/python3 -u /agent/meow.py < /agent/request.txt; echo "ended $?"', extra=('--bind', str(agent), '/agent'), env=env, seconds=LIMIT + 60, out=f)
        seconds = round(time.time() - start)
        door.kill()
        diff = sp.run(['diff', '-ruN', '-x', '__pycache__', '-x', '.pytest_cache', '-x', '.git', str(work / 'dask-base'), str(dest / 'tree')], capture_output=True, text=True).stdout
        (dest / 'change.diff').write_text(diff)
        turns = [json.loads(line) for line in open(agent / 'turns.jsonl')] if (agent / 'turns.jsonl').exists() else []
        used = [t['response']['usage']['prompt_tokens'] for t in turns if t['kind'] == 'turn' and t['response'].get('usage')]
        result = dict(name=name, seconds=seconds, requests=len(used), largest_prompt=max(used, default=0), changed_lines=sum(l[:1] in '+-' and l[:3] not in ('+++', '---') for l in diff.splitlines()), **grade(work, dest / 'tree', item, data, dest))
        (dest / 'result.json').write_text(json.dumps(result, indent=1))
        print(json.dumps({k: v for k, v in result.items() if k != 'broken'}), flush=True)
        shutil.rmtree(dest / 'tree')


if __name__ == '__main__':
    main()
