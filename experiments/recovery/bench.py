"""bench.py MODE SPLIT OUT [--seeds 1 2] [--policies ..] [--cost N] [--only TEXT]: MODE is
  matrix    a stock run of every job to its first certain failure; from there every strategy once, until the part passes or the next certain failure
  policies  every policy on every job to the end, under one cost; a smaller budget is read off the same run, as no policy looks at what is left
  twice     the same stock run two times: must be the same tokens
OUT/rows.jsonl is added to and what is there is not done again; receipts are in OUT/receipts. Environment: SOCRATES (command, without the traces folder: {} stands for it), RAW (folder of the recorded runs, for the first prompt)."""
import argparse, hashlib, json, os, time
from pathlib import Path
import live, prompts, recover, tasks, world
from receipts import Journal
def main():
    a = argparse.ArgumentParser(); a.add_argument('mode'); a.add_argument('split'); a.add_argument('out', type=Path); a.add_argument('--seeds', type=int, nargs='+', default=[1, 2]); a.add_argument('--policies', nargs='+', default=['none', 'retry', 'random', 'ranked', 'rules']); a.add_argument('--cost', type=float); a.add_argument('--only', default=''); a.add_argument('--part', default='0/1', help='K/N: every Nth job, both seeds; a job stays on one machine'); a = a.parse_args()
    print('sandbox has', len(world.preflight()), 'tools', flush=True)
    if a.split != 'smoke':
        for l in Path('frozen.sha256').read_text().splitlines(): d, f = l.split(); assert hashlib.sha256(Path(f).read_bytes()).hexdigest() == d, f'{f} has changed'
    if a.split == 'test': assert recover.REGISTRY['ranked_from'].startswith('dev'), 'the order must come from the dev matrix first'
    a.out.mkdir(parents=True, exist_ok=True); (a.out / 'traces').mkdir(exist_ok=True); rows = a.out / 'rows.jsonl'; done = {json.dumps(json.loads(l)['key']) for l in rows.open()} if rows.exists() else set()
    s = live.Socrates(os.environ['SOCRATES'].replace('{}', str(a.out / 'traces'))); first = prompts.template(s, os.environ['RAW']); J = Journal(a.out / 'receipts'); lim = recover.REGISTRY['limits']; stock = recover.REGISTRY['stock']
    def put(key, **r):
        with rows.open('a') as f: f.write(json.dumps(dict(key=key, **r)) + '\n')
        print(*key, ' '.join(f'{k}={v}' for k, v in r.items() if k in ('end', 'passed', 'final', 'cost', 'seconds', 'why', 'tried')), (r.get('failure') or {}).get('kind', ''), flush=True)
    def about(st, L, job): c, t = L.used(); return dict(end=st.end, passed=''.join('01'[p] for p in st.turns[-1].passed), final=st.end == 'answered' and job.final(st.world) and (L.cost is None or c <= L.cost), absent=sorted({x for t in st.turns for x in t.absent}), files_right=job.final(st.world), failure=st.failure, turns=len(st.turns), context=len(st.tokens), cost=round(c), seconds=round(t, 1), ledger={k: [v[0], round(v[1], 2)] for k, v in L.t.items()})
    for seed in a.seeds:
        for n, j in enumerate(tasks.build(a.split)):
            if a.only not in j['id'] or n % int(a.part.split('/')[1]) != int(a.part.split('/')[0]): continue
            keys = [[j['id'], seed, x] for x in (['first', *recover.S] if a.mode == 'matrix' else [f"fixed:{recover.REGISTRY['fixed']}" if p == 'fixed' else p for p in a.policies] if a.mode == 'policies' else ['twice'])]
            if all(json.dumps(k) in done for k in keys): continue
            job = live.Job(j); r = live.Runner(s, a.out / 'traces', J, lim); prompt = first(j['request']); fam = dict(family=j['family'], parts=len(j['parts']), machine=os.environ.get('MACHINE', 'ryzen'))
            if a.mode == 'policies':
                k = seed + sum(map(ord, j['id'])); order = keys[k % len(keys):] + keys[:k % len(keys)]
                L0 = live.Ledger(cost=a.cost); b = r.begin(job, prompt, case=j['id'], seed=seed); st0 = r.go(job, b, len(prompt), seed, stock, L0)   # once for all policies: the same seed gives the same run
                for key in order:
                    if json.dumps(key) in done: continue
                    L = live.Ledger(cost=a.cost); L.t = {} if key[2] == 'none' and st0.failure else {k: list(v) for k, v in L0.t.items()}; st, H = recover.solve(r, job, prompt, key[2], seed, L, first=st0); put(key, **fam, **about(st, L, job), tried=len(H), history=H)
                continue
            L = live.Ledger(); b = r.begin(job, prompt, case=j['id'], seed=seed); st = r.go(job, b, len(prompt), seed, stock, L)
            if a.mode == 'twice': again = r.go(job, b, len(prompt), seed, stock, live.Ledger()); put(keys[0], same=again.tokens == st.tokens, end=st.end, **fam); assert again.tokens == st.tokens, 'not the same run'; continue
            if json.dumps(keys[0]) not in done: put(keys[0], **fam, **about(st, L, job))
            if not st.failure: continue
            F = recover.Facts(); F.see(job, st); i = st.failure['part']
            for name in recover.S:
                if json.dumps([j['id'], seed, name]) in done: continue
                ok, why = recover.place(st, name)
                if not ok: put([j['id'], seed, name], **fam, eligible=False, why=why); continue
                L = live.Ledger(); c = recover.branch(r, job, st, name, seed * 1000 + 1, L, F, until=i); put([j['id'], seed, name], **fam, eligible=True, kind=st.failure['kind'], part=i, helped=c.end == 'passed', held=sum(len(t.held) for t in c.turns), **about(c, L, job))
if __name__ == '__main__': main()
