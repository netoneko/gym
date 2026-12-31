"""cohort.py RAW OUT --server URL: which failed runs are opened, by rule and before anyone looks. Writes OUT/cohort.json and the runs in Socrates' form.
Class of a failed chain: `invents` if it wrote over its unread input, else the kind of its first wrong part: `twice`, `swap`, `other`. Two of each, in the order of sha256(name), no job twice while others are left.
Window: from the turn at which all parts before the wrong one held (invents: turn 0) to the last turn that wrote the wrong part's file (invents: the one that wrote over the input). A place is a turn in it and a number of words, in steps of 16.
Left out, with the reason: a run whose commands do not give the recorded output and status again in a new sandbox, or whose turns are too long for Socrates."""
import argparse, hashlib, json, re, sys
from pathlib import Path
sys.path[:0] = ['../look', '../lists', '../task-management', '../atlas']
import look_jobs
from episode import http
from sandbox import Box
from run import call_bash
from convert import convert, MODEL
J = {j['id']: j for j in look_jobs.build('main')}; STEP = 16; ROOM = 12288 - 1024
def writes(f, c): return re.search(rf'(>\s*|tee\s+|-i\s[^|;&]*|\bmv\b[^;&|\n]*\s)["\']?(/testbed/)?{re.escape(f)}\b', c)
def source(j): return re.findall(r'> (\S+)$', j['parts'][0]['setup'])[-1]
def command(t): return ' ; '.join(str(e['args'].get('command', '')) for e in t['events'] if e['name'] == 'bash')
def classify(r):
    """(class, wrong part, first turn, last turn) of a failed chain."""
    j = J[r['case']]; g = r['grade']['parts']; bad = g.index(False); src = source(j); T = r['turns']; seen = False
    for n, t in enumerate(T):
        c = command(t)
        if writes(src, c) and not seen: return 'invents', 0, 0, n
        if re.search(rf'\b(cat|head|tail|nl|od|less|sort|sed|grep)\b[^|;&>\n]*{re.escape(src)}|<\s*{re.escape(src)}', c): seen = True
    held = [all(e['hold'][:bad]) for t in T for e in t['events'] if e.get('hold')]; first = 0
    if bad:
        first = next((n + 1 for n, t in enumerate(T) if any(e.get('hold') and all(e['hold'][:bad]) for e in t['events'])), None)
        if first is None: return 'unclear', bad, 0, 0
    W = [n for n, t in enumerate(T) if n >= first and writes(j['parts'][bad]['out'], command(t))]; kind = j['parts'][bad]['kind']
    return (kind if kind in ('twice', 'swap') else 'other'), bad, first, (W[-1] if W else len(T) - 1)
def replay(r, upto):
    """The sandbox as it was before turn `upto`, and the outputs that differ from the recorded ones. The caller closes the box."""
    b = Box(); off = []
    for p in J[r['case']]['parts']: assert not b.run(p['setup'])[1]
    for n, t in enumerate(r['turns'][:upto]):
        for e in t['events']:
            if e['name'] != 'bash': continue
            got = call_bash(b, e['args'] or None)
            if got != (e['output'], e['status']): off.append(dict(turn=n, listing=bool(re.search(r'\bls\b|\bstat\b', str(e['args']))), status_same=got[1] == e['status']))
    return b, off
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('raw', type=Path); a.add_argument('out', type=Path); a.add_argument('--server', required=True); a = a.parse_args(); D = {}; left = []; pool = {}
    for p in sorted(a.raw.glob('chain-*.json')):
        r = json.loads(p.read_text())
        if r['grade']['success']: continue
        k, bad, first, last = classify(r); pool.setdefault(k, []).append((hashlib.sha256(p.stem.encode()).hexdigest(), p.stem, r, bad, first, last))
    print({k: len(v) for k, v in pool.items()}); jobs = set(); chosen = []
    def fit(name, r, last):
        if any(len(t['prompt_ids']) + len(t['output_ids']) > ROOM for t in r['turns'][:last + 1]): return 'too long'
        b, off = replay(r, last); b.close(); return 'other output when repeated' if any(not o['listing'] or not o['status_same'] for o in off) else None
    for k in ('invents', 'swap', 'twice', 'other'):
        got = 0; L = sorted(pool.get(k, []), key=lambda x: x[0])
        for x in [x for x in L if x[2]['case'] not in jobs] + [x for x in L if x[2]['case'] in jobs]:
            if got == 2: break
            _, name, r, bad, first, last = x
            if r['case'] in jobs and any(y[2]['case'] not in jobs for y in L if y[1] not in {c['name'] for c in chosen} | {l['name'] for l in left}): continue
            why = fit(name, r, last)
            if why: left.append(dict(name=name, kind=k, why=why)); continue
            got += 1; jobs.add(r['case']); chosen.append(dict(name=name, kind=k, wrong_part=bad, part_kind=J[r['case']]['parts'][bad]['kind'], first=first, last=last, turns=len(r['turns']), sha256=hashlib.sha256((a.raw / f'{name}.json').read_bytes()).hexdigest())); R = r
            a.out.mkdir(parents=True, exist_ok=True); (a.out / f'{name}.json').write_text(json.dumps(convert(r)))
            D[name] = [[json.loads(http('/detokenize', dict(tokens=t['output_ids'][i:i + STEP]), server=a.server))['content'] for i in range(0, len(t['output_ids']), STEP)] for t in r['turns'][:last + 1]]
    (a.out / 'manifest.json').write_text(json.dumps(dict(model_sha256=MODEL))); (a.out / 'words.json').write_text(json.dumps(D)); Path('cohort.json').write_text(json.dumps(dict(chosen=chosen, left_out=left, pool={k: len(v) for k, v in pool.items()}), indent=1) + '\n')
    for c in chosen: print({k: v for k, v in c.items() if k != 'sha256'})
    print('left out', left)
