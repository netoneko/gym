#!/bin/bash
set -euo pipefail
episode=${1:?actor journal required}
directory=${2:?output directory required}
sage=${ATLAS_SAGE_BIN:?set ATLAS_SAGE_BIN}
model=${GYM_RUN_MODEL:?set GYM_RUN_MODEL}
mkdir "$directory"
python3 - "$episode" "$directory/prompt.json" <<'PY'
import json
from pathlib import Path
import sys

source, target = map(Path, sys.argv[1:])
turn = json.loads(source.read_text())['turns'][0]
target.write_text(json.dumps(turn['prompt_ids']) + '\n')
PY
for profile in off on on off; do
    index=$(find "$directory" -maxdepth 1 -name "$profile-*.jsonl" | wc -l)
    args=()
    if [[ $profile == on ]]; then
        args=(--stats --blocks 15,19,23,31)
    fi
    nice -n 10 "$sage" "$model" --ids --count 64 --ignore-eog --ctx 12288 --threads 8 \
        --batch 2048 --ubatch 512 --flash-attn on --gpu-layers 99 "${args[@]}" \
        < "$directory/prompt.json" > "$directory/$profile-$index.jsonl" \
        2> "$directory/$profile-$index.log"
done
if rg -in 'failed to decode|failed to process|decode (failed|error)|error (in|during) decode' "$directory" -g '*.log'; then
    exit 1
fi
python3 - "$directory" <<'PY'
import json
from pathlib import Path
import statistics
import sys

root = Path(sys.argv[1])
runs = list(root.glob('*-*.jsonl'))
data = {}
for path in runs:
    ids, timing, *_ = map(json.loads, path.read_text().splitlines())
    if len(ids) != 64:
        raise RuntimeError(f'short sample {path.name}')
    data[path.stem] = (ids, timing)
pairs = dict(ids_equal=len({tuple(ids) for ids, _ in data.values()}) == 1)
for profile in ('on', 'off'):
    pairs[profile] = {k: statistics.median(t[k] for n, (_, t) in data.items() if n.startswith(profile))
                      for k in ('prefill_ms', 'decode_ms', 'tokens_per_second')}
print(json.dumps(pairs))
(root / 'summary.json').write_text(json.dumps(pairs, indent=2) + '\n')
PY
