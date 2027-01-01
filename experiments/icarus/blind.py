"""blind.py OUT RUN TASK UPTO TURNS SEED..: the control for seat.py. From the same place, with the same Bonsai, plain branches one after the other and nobody who chooses. Each goes on to a final answer or to TURNS turns. Graded at the end."""
import json, os, sys, time
from dataclasses import replace
from pathlib import Path
import joined, live, seat
from receipts import Journal
out, run, task, upto, most, seeds = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), list(map(int, sys.argv[6:])); out.mkdir(parents=True)
J = joined.Joined(live.Socrates(os.environ['SOCRATES']), out / 'work', Journal(out / 'receipts')); F = seat.E / f'errands/collect/{task}.files'; S, D = joined.recorded(J, run, F if F.exists() else None, upto); assert not D; at = S[-1]; rows = []
for sd in seeds:
    t0 = time.monotonic(); st = replace(at, name=f's{sd}:0', head=J.j.add('rewind', at.head, strategy='RF', at=at.name, seed=sd, branch=f's{sd}')); n = 0; cost = []
    while not st.end and n < most: n += 1; st = J.turn(st, f's{sd}:{n}', sd); cost.append(st.cost); print(time.strftime('%T'), st.name, st.cost['prompt'], st.cost['written'], st.end, [c['name'] for c in st.did], file=sys.stderr, flush=True)
    rows.append(dict(seed=sd, turns=n, end=st.end or 'turns', grade=seat.grade(task, st, out / f'graded/s{sd}'), seconds=round(time.monotonic() - t0, 1), written=sum(c['written'] for c in cost))); (out / 'row.json').write_text(json.dumps(dict(at=at.name, run=run.name, most=most, rows=rows), indent=1)); print('ROW', json.dumps(rows[-1]), file=sys.stderr, flush=True)
