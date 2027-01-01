"""prevent.py SPLIT OUT [--seeds 1 2] [--part K/N]: does wording or a guard prevent failures? No recovery, no compaction: Bonsai works until he says he is done or the cap is reached.
  A the sentences          B the contract          C A with the guard          D B with the guard
With the same seed C is A, token for token, until the guard holds something; where it would have held nothing in A, the row of C is that of A, marked `same_as`. The same for D and B."""
import argparse, hashlib, json, os, time
from pathlib import Path
import live, prompts, recover, tasks2, world
from receipts import Journal
CAP = 12000
def story(job, st):
    """What happened, from the turns: mistakes moved on from, which of them he mended himself, the first harm to a given file."""
    T = st.turns; harm = next((n for n, t in enumerate(T) if any(t.before.content().get(f) != t.after.content().get(f) for f in job.fixed)), None); wrong, mended = [], []
    for i in range(len(job.parts)):
        W = [n for n, t in enumerate(T) if i in t.wrote and not t.passed[i]]
        left = [n for n in W if any(set(t.wrote) - {i} for t in T[n + 1:]) and not any(t.passed[i] for t in T[n + 1:next(k for k in range(n + 1, len(T)) if set(T[k].wrote) - {i})])]
        if left: wrong.append(i); mended += [i] * T[-1].passed[i]
    return dict(path=[''.join('01'[p] for p in t.passed) for t in T], wrote=[list(t.wrote) for t in T], harm=harm, wrong_and_moved_on=wrong, mended_later=mended, held=sum(bool(t.held) for t in T), would=[n for n, t in enumerate(T) if t.would], failed_commands=sum(c['status'] != 0 for t in T for c in t.commands), absent=sorted({x for t in T for x in t.absent}), in_thought=sum(bool(t.commands) and '</think>' not in t.written for t in T), lost=[i for i in range(len(job.parts)) if not T[-1].passed[i] and any(t.passed[i] for t in T)])
def main():
    a = argparse.ArgumentParser(); a.add_argument('split'); a.add_argument('out', type=Path); a.add_argument('--seeds', type=int, nargs='+', default=[1, 2]); a.add_argument('--part', default='0/1'); a.add_argument('--only', nargs='+', help='JOB or JOB:ARM, to try one; not for a test'); a = a.parse_args(); K, N = map(int, a.part.split('/')); world.preflight()
    for l in Path('frozen-3.sha256').read_text().splitlines(): d, f = l.split(); assert hashlib.sha256(Path(f).read_bytes()).hexdigest() == d, f'{f} has changed'
    a.out.mkdir(parents=True, exist_ok=True); (a.out / 'traces').mkdir(exist_ok=True); rows = a.out / 'rows.jsonl'; done = {tuple(r['key']): r for r in map(json.loads, rows.open())} if rows.exists() else {}
    s = live.Socrates(os.environ['SOCRATES'].replace('{}', str(a.out / 'traces'))); first = prompts.template(s, os.environ['RAW']); J = Journal(a.out / 'receipts')
    for seed in a.seeds:
        for n, j in enumerate(tasks2.build(a.split)):
            if n % N != K or a.only and not any(x.split(':')[0] == j['id'] for x in a.only): continue
            for text, guarded in ((('A', 'C'), ('B', 'D')) if (n + seed) % 2 else (('B', 'D'), ('A', 'C'))):
                for arm in (text, guarded):
                    key = (j['id'], seed, arm)
                    if key in done or a.only and not {j['id'], f"{j['id']}:{text}"} & set(a.only): continue
                    if arm == guarded and not (b := done[j['id'], seed, text])['would']: r = dict(b, key=list(key), same_as=text)
                    else:
                        job = live.Job(j); L = live.Ledger(cost=CAP); t = time.monotonic(); p = first(j['contract'] if text == 'B' else j['request']); run = live.Runner(s, a.out / 'traces', J, recover.REGISTRY['limits']); b = run.begin(job, p, case=j['id'], seed=seed, arm=arm, version=j['version']); st = run.go(job, b, len(p), seed, recover.REGISTRY['stock'], L, guard=arm == guarded, stop=False); c, _ = L.used()
                        r = dict(key=list(key), family=j['family'], parts=len(j['parts']), machine=os.environ.get('MACHINE', 'ryzen'), end=st.end, passed=''.join('01'[x] for x in st.turns[-1].passed), final=st.end == 'answered' and job.final(st.world) and c <= CAP, cost=round(c), seconds=round(time.monotonic() - t, 1), prompt=len(p), context=len(st.tokens), turns=len(st.turns), ledger={k: [v[0], round(v[1], 2)] for k, v in L.t.items()}, receipt=st.head, **story(job, st))
                    done[key] = r
                    with rows.open('a') as f: f.write(json.dumps(r) + '\n')
                    print(*key, r['end'], r['passed'], 'RIGHT' if r['final'] else '-', 'harm' if r['harm'] is not None else '', f"held {r['held']}", f"cost {r['cost']}", f"{r['seconds']:.0f} s", 'same as ' + r['same_as'] if 'same_as' in r else '', flush=True)
if __name__ == '__main__': main()
