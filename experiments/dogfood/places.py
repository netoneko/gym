"""places.py: the places of the rewind study, by rule and before any try. Plan: docs/plan-back.md. Prints JSON.
The bad write: the first turn in the window whose command writes the file of the first wrong part and leaves it wrong (invents: the turn that writes over the input; if it never wrote the file: its last turn). A run whose bad write is at a turn where Diogenes passes is left out.
Places, from near to far: half the command written; the call begins; the thought closes; 3/4, 1/2, 1/4 of the thought; the turn's start; the start of the turn before, and of the one 3 before. A place outside the window, or where Diogenes passes, is left out."""
import json, os, sys, tempfile
from pathlib import Path
from cohort import writes
from lab import Lab
CLOSE, CALL = 248069, 248058
NAMES = ['command 1/2', 'call', 'close', 'thought 3/4', 'thought 1/2', 'thought 1/4', 'start', 'start, 1 before', 'start, 3 before']
def bad_write(k):
    c, T = k.c, k.r['turns']
    if c['kind'] == 'invents': return c['last']
    for n in range(c['first'], c['last'] + 1):
        for e in T[n]['events']:
            if e['name'] == 'bash' and writes(k.judge.out, str(e['args'].get('command', ''))) and not e['hold'][c['wrong_part']]: return n
    return c['last']   # it never wrote it: its last turn ran on until it was cut
def places(k):
    n = bad_write(k); ids = k.r['turns'][n]['output_ids']; call = ids.index(CALL) if CALL in ids else len(ids)
    if k.chickens(n): return []
    close = ids.index(CLOSE) if CLOSE in ids[:call] else None; end = call if close is None else close   # some calls begin inside the thought
    L = [(n, (call + len(ids)) // 2), (n, call), (n, close), (n, end * 3 // 4), (n, end // 2), (n, end // 4), (n, 0), (n - 1, 0), (n - 3, 0)]
    back = lambda t, w: len(ids) - w if t == n else len(ids) + sum(len(k.r['turns'][i]['output_ids']) for i in range(t, n))
    return [dict(case=k.c['name'], name=a, turn=t, at=w, back=back(t, w)) for a, (t, w) in zip(NAMES, L) if w is not None and w < len(k.r['turns'][t]['output_ids']) and k.c['first'] <= t and not k.chickens(t)]
if __name__ == '__main__':
    lab = Lab(Path(tempfile.mkdtemp()) / 'none.jsonl'); D = []
    for name in lab.C: D += places(lab.case(name))
    lab.close(); print(json.dumps(D, indent=0))
