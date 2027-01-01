"""pilot.py OUT SEED [TASK..]: each errand in each arm (ARMS), the server started anew with the arm's window before every run, so nothing is in its cache. A run that is there is not run again.
SERVE: the command that starts the server, with {context} in it. The plan: docs/plan-deterministic-compaction.md."""
import json, os, re, subprocess, sys, time
from pathlib import Path
H = Path(__file__).resolve().parent; V = H.parent / 'vibe'; sys.path.insert(0, str(V))
import grade, look
ARMS = {a: (w, m) for a, w, m in [(x, c, k) for x, (c, k) in zip('ABCDEFGHI', [(c, k) for c in (12288, 16384, 24576) for k in ('summary', 'deterministic', 'none')])]}
TASKS = ['preferences', 'inventory', 'elapsed', 'meeting', 'dispatch', 'reservations']
def settings(arm):
    w, m = ARMS[arm]; return dict(CONTEXT=str(w), COMPACT_MODE='deterministic' if m == 'deterministic' else 'summary', COMPACT_AT=str(w * 3 // 4 if m == 'summary' else 0), MEMORY='{"reserve": 2048, "trigger": 0.75, "target": 0.5, "recent": 4}' if m == 'deterministic' else '')
def memory(d):
    """What compaction did and cost, from meow's log; the prompt after each one, as counted and as the server read it."""
    L = [json.loads(l) for l in open(d / 'log/turns.jsonl')]; c = [r for r in L if r['kind'] in ('memory', 'compact')]; out = (d / 'out.txt').read_text(errors='replace'); after = []
    for i, r in enumerate(L):
        if r['kind'] in ('memory', 'compact'):
            t = next((x for x in L[i + 1:] if x['kind'] == 'turn' and x['response'].get('usage')), None); g = (t or {}).get('response', {}).get('timings', {})
            after.append(dict(at=round(r['t_start'] - L[0]['t_start'], 1), seconds=round(r['latency_s'], 2), before=r['request'].get('prompt_tokens'), counted=r['request'].get('tokens'), read=t and t['response']['usage']['prompt_tokens'], cached=g.get('cache_n'), prefill_s=g.get('prompt_ms') and round(g['prompt_ms'] / 1000, 1)))
    seen = {}; again = 0
    for r in L:
        if r['kind'] == 'turn': 
            for m in r['request']['messages'][-1:]:
                if m.get('role') == 'tool': seen[m['tool_call_id']] = m['content']
    calls = {c['id']: [c['function']['name'], c['function']['arguments']] for r in L if r['kind'] == 'turn' for c in (r['response'].get('choices') or [{}])[0].get('message', {}).get('tool_calls') or []}; pairs = [json.dumps([calls[i], t]) for i, t in seen.items() if i in calls]
    full = re.search(r'the context is full[^\n]*', out); cap = re.search(r'request cap[^\n]*', out)
    return dict(compactions=len(c), compact_s=round(sum(r['latency_s'] for r in c), 1), after=after, same_call_and_output=len(pairs) - len(set(pairs)), looks_s=round(sum(r['latency_s'] for r in L if r['kind'] == 'memory-saw'), 2), end=full.group(0) if full else cap.group(0) if cap else 'deadline' if json.loads((d / 'row.json').read_text())['status'] in (124, 143) else 'done')
if __name__ == '__main__':
    out, seed = Path(sys.argv[1]), int(sys.argv[2]); arms = os.environ.get('ARMS', 'A E F H I').split()
    for n, t in enumerate(sys.argv[3:] or TASKS):
        for arm in arms[n % len(arms):] + arms[:n % len(arms)]:
            d = out / f'{arm}-{t}-{seed}'
            if (d / 'graded.json').exists(): continue
            if d.exists(): sys.exit(f'{d} was begun and not finished: look first')
            subprocess.run(os.environ['SERVE'].format(context=ARMS[arm][0]), shell=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); f = V.parent / f'errands/collect/{t}.files'
            subprocess.run([V / 'run.sh', 'meow-files', 'bonsai', V.parent / f'errands/collect/{t}.txt', f if f.is_dir() else '-', d, str(seed)], check=True, stdout=subprocess.DEVNULL, env=dict(os.environ, TURNS='60', SECONDS_MAX='600', **settings(arm)))
            r = json.loads((d / 'row.json').read_text()); g, why = grade.grade(t, d); r.update(arm=arm, window=ARMS[arm][0], mode=ARMS[arm][1], task=t, grade=g, why=why, **look.measure(d), **memory(d)); (d / 'graded.json').write_text(json.dumps(r))
            print(arm, t, seed, g, f"{r['seconds']:.0f} s, {r['end']}, requests {r['requests']}, peak {r['peak']}, compactions {r['compactions']} in {r['compact_s']} s, same again {r['same_call_and_output']}", '|', '; '.join(why)[:120], flush=True)
    print('over')
