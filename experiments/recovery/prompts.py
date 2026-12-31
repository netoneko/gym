"""prompts.py: the first prompt of a job as tokens: the recorded one of a `plain` run with the request put in. The text goes through Socrates' own tokenizer; for a recorded job it must give the recorded tokens."""
import json
from pathlib import Path
def template(s, raw, first='chain-9'):
    import sys; sys.path[:0] = [str(Path(__file__).resolve().parent / '../look')]; import look_jobs
    ids = json.loads((Path(raw) / f'{first}-plain-21.json').read_text())['turns'][0]['prompt_ids']; text = s.ask('text ' + json.dumps(ids))['text']; job = next(j for j in look_jobs.build('main') if j['id'] == first); assert text.count(job['request']) == 1; T = text.replace(job['request'], '\0'); assert s.tokens(text) == ids, 'text and tokens do not agree'
    return lambda request: s.tokens(T.replace('\0', request))
