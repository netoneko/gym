"""fixture.py OUT LOAD FAMILY: the right solution of a pilot task, taken from upstream's own answer files and done with the tools that Bonsai has: the judge must accept it. Never shown to the model."""
import csv, datetime, json, sys
from pathlib import Path
import os, run
out, load, fam = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]; (out / 'box').mkdir(parents=True); b = run.Box(out, load, fam, 0); g = b.ask(None, 240); assert 'failed' not in g, g; G = Path(os.environ['LOCA']) / f'states/{load}-{fam}-0/t/groundtruth_workspace'; C = []; put = lambda name, text: C.append(['python_execute_python_execute', dict(code=f'open({name!r}, "w").write({text!r})')])
if fam == 'CanvasListTestS2LEnv': [put(p.name, p.read_text()) for p in G.glob('*.csv')]
if fam == 'ABTestingS2LEnv':
    t = (G / 'expected_ratio.csv').read_text(); put('record.csv', t); a, z = (float(x.strip('%')) for x in [r for r in csv.reader(t.splitlines()) if r and r[0].startswith('overall')][0][1:3])
    C.append(['google_cloud_storage_create_bucket', dict(bucket_name='promo-assets-for-b')] if z > a else ['google_cloud_logging_write_log', dict(log_name='abtesting_logging', message=str({'status': 'AB_Test_Concluded', 'winner': 'A', 'action': 'No_Change'}))])
if fam == 'SetConfCrDdlS2LEnv':
    for c in json.loads((G / 'conference_metadata.json').read_text())['target_info']['conferences']:
        d = datetime.datetime.fromisoformat(c['deadline']) - datetime.timedelta(hours=3); C.append(['calendar_create_event', dict(summary=f"{c['conference']} {c['track']} camera-ready", start=dict(dateTime=d.isoformat()), end=dict(dateTime=(d + datetime.timedelta(minutes=30)).isoformat()))])
for c in C: r = b.ask(dict(calls=[c]), 60); print(c[0], str(r)[:160])
v = b.ask(dict(calls=[['claim_done_claim_done', {}]]), 120); b.close(); print(load, fam, 'PASS' if v.get('verdict', {}).get('reward') == 1 else f'FAIL {v}')
