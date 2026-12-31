"""convert.py RAW OUT CASE-ARM-SEED...: recorded `look` runs in the form Socrates opens. The token ids are the recorded ones, nothing is made again. The jobs' hidden tests and what held after each command stay out."""
import json, sys
from pathlib import Path
MODEL = '1f884aa56aacd2bbbb2e4b7abaead2b1102b74a9c75a23fc33dab916813a384d'
def convert(r):
    none = dict(tasks=[], page=[]); T = [dict(prompt_ids=t['prompt_ids'], output_ids=t['output_ids'], before=none, events=[]) for t in r['turns']]
    return dict(schema=1, case=r['case'], intent='bash job', names='bash', split='search', seed=r['seed'], turns=T, first=None, grade={})
if __name__ == '__main__':
    raw, out = map(Path, sys.argv[1:3]); out.mkdir(parents=True, exist_ok=True); (out / 'manifest.json').write_text(json.dumps(dict(model_sha256=MODEL)))
    for n in sys.argv[3:]: (out / f'{n}.json').write_text(json.dumps(convert(json.loads((raw / f'{n}.json').read_text()))))
