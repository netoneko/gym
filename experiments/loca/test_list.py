"""test_list.py OUT: the loop with the short list, with a script for a model: lookups, an unknown name, a lookup beside a real call, a call without a lookup, the right solution, the judge."""
import json, os, sys
from pathlib import Path
O = Path(sys.argv[1]).resolve(); O.mkdir(parents=True); G = Path(os.environ['LOCA']) / 'states/8k-CanvasListTestS2LEnv-0/t/groundtruth_workspace'; put = lambda p: ['python_execute_python_execute', dict(code=f'open({p.name!r}, "w").write({p.read_text()!r})')]; A, B = map(put, sorted(G.glob('*.csv')))
S = [[['describe_tool', dict(names='python_execute_python_execute, nope')]], [['filesystem_list_allowed_directories', {}], ['describe_tool', dict(names='claim_done_claim_done')], A], [['describe_tool', {}]], [B], [['claim_done_claim_done', {}]]]; (O / 's.json').write_text(json.dumps(S))
os.environ.update(SOCRATES=f'{sys.executable} {Path(__file__).with_name("fake.py")} . {O / "s.json"}', SOCRATES_PUT=f"tee {O / 'put.json'}", MACHINE='none')
import run; run.main(O / 'r', '8k', 'CanvasListTestS2LEnv', 0, 16384, 1, True)
T = json.loads((O / 'r/turns.json').read_text()); R = json.loads((O / 'r/row.json').read_text()); a = [t['answers'] for t in T]
assert '"code"' in a[0][0] and 'no tool named nope' in a[0][0] and a[0][0].count('\n') == 1, a[0]
assert 'llowed' in a[1][0] and 'claim the task is done' in a[1][1] and 'Return code: 0' in a[1][2], a[1]
assert 'Give the names' in a[2][0] and R['right'] and R['end'] == 'claimed done' and R['tools'] == 'list' and R['turns'] == 5, R
print('ok')
