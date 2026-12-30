"""Write the atlas index and layer-by-offset table from the fitted rows."""
import argparse
import json
from pathlib import Path

PRIMARY = ('work_remaining', 'bash', 'task_add', 'task_done', 'task_update',
           'task_list', 'terminal', 'blocked_report', 'invalid_call', 'wrong_done', 'verified_end')
EARLY = ('prompt', 'think4', 'think8', 'think16', 'think32')
BLOCKS = (15, 19, 23, 31)


def quality(row):
    return (row['development']['probe_balanced_accuracy'] -
            row['development']['logit_balanced_accuracy'])


def triplet(row):
    return ' / '.join(f"{row[key]['balanced_accuracy']:.3f}" for key in ('probe', 'visible', 'shuffled'))


def report(path, rows, parity):
    by_key = {(r['point'], r['target'], r['block']): r for r in rows}
    with path.open('x') as md:
        def line(msg=''):
            print(msg, file=md)

        line('# Bonsai activation atlas')
        line()
        line('The prompt is the checkpoint before the model emits a thinking token. '
             'The next four rows use the tokens the model actually emitted. '
             'Each cell shows balanced accuracy for the probe, best causal visible baseline, '
             'and grouped shuffled control. The CSV adds the stronger visible-plus-logits '
             'comparison when applicable, precision, calibration, and whole-template intervals.')
        line()
        for target in ('work_remaining', 'bash', 'terminal', 'task_add', 'task_done'):
            line(f'## {target.replace("_", " ").capitalize()}')
            line()
            line('| Point | Block 15 | Block 19 | Block 23 | Block 31 |')
            line('|---|---|---|---|---|')
            for point in EARLY:
                vals = [by_key.get((point, target, b)) for b in BLOCKS]
                line('| ' + ' | '.join([point, *(triplet(v) if v else '—' for v in vals)]) + ' |')
            line()
        line('## Early paths for inspection')
        line()
        line('The prompt block for each target is selected on grouped main predictions. '
             'The held-out examples below are diagnostic cases. A strong observed-action '
             'score alone does not establish that the action was necessary.')
        line()
        for target in PRIMARY:
            candidates = [r for r in rows if r['point'] == 'prompt' and r['target'] == target]
            if not candidates:
                line(f'- **{target.replace("_", " ")}** had too few examples at the prompt.')
                continue
            row = max(candidates, key=quality)
            change = row['probe']['balanced_accuracy'] - row['logits']['balanced_accuracy']
            ci = row['intervals']['probe_minus_logits']
            line(f"- **{target.replace('_', ' ')}**, block {row['block']}. "
                 f"{triplet(row)} probe / visible / shuffle. "
                 f"Visible plus logits {row['logits']['balanced_accuracy']:.3f}. "
                 f"Probe gain over logits {change:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]. "
                 f"{row['positives']} positives in {row['heldout_rows']} held-out decisions.")
            for e in row['evidence']:
                kind = e['category'].replace('_', ' ')
                line(f"  - {kind.capitalize()} at `{e['run']}` turn {e['turn'] + 1}, "
                     f"token {e['prefix_tokens']}. Observed `{e['observed']}`, "
                     f"offline candidate actions `{', '.join(e['admissible'])}`.")
        line()
        line('## Replay')
        line()
        line(f"Sage reproduced all {parity['tokenizer_checks']} checked prompt token sequences. "
             f"Prompt logit argmax agreed on {parity['prompt_argmax_matches']} of "
             f"{parity['prompt_compared']} checkpoints. Exact emitted IDs were teacher forced. "
             'The actor did not export hidden states, so cross-engine residual equality cannot '
             'be inferred from token alignment. Compare residual rows and Sage logits with the '
             'profiling-on/off check linked from the run report.')
        line()
        line('Turn numbers in the evidence are one-based here and zero-based in JSON. '
             'State byte offsets address the uncompressed little-endian capture. '
             'The readout files score a residual direction. The JSONL records the fitted '
             'weight on that direction, calibration, and the threshold used for the joint score.')
        line()
        line('[Per-feature CSV](atlas.csv) · [Atlas records and evidence](atlas.jsonl) · '
             '[Sage readouts](readouts) · [Run report](../task-atlas.md)')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory', type=Path)
    args = ap.parse_args()
    root = args.directory
    rows = [json.loads(line) for line in (root / 'atlas.jsonl').read_text().splitlines()]
    parity = json.loads((root / 'parity.json').read_text())
    report(root / 'atlas.md', rows, parity)


if __name__ == '__main__':
    main()
