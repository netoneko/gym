"""Snapshot the builder inputs without following unrelated benchmark runs."""
import argparse
import hashlib
import json
from pathlib import Path

from build import finished, run_names, task_path


def freeze(source, destination):
    destination.mkdir(mode=0o700)
    manifest = {}
    for name in run_names():
        run = destination / name
        run.mkdir()
        rows = run / 'rows.jsonl'
        rows.write_bytes((source / name / rows.name).read_bytes())
        manifest[str(rows.relative_to(destination))] = hashlib.sha256(rows.read_bytes()).hexdigest()
        for task in sorted({row['task'] for row in finished(rows)}):
            relative = Path(name) / task_path(task)
            target = destination / relative
            target.parent.mkdir(exist_ok=True)
            raw = (source / relative).read_bytes()
            target.write_bytes(raw)
            manifest[str(relative)] = hashlib.sha256(raw).hexdigest()
    (destination / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    freeze(args.source, args.destination)
