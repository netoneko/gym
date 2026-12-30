"""Summarize paired behavior and stock outcomes with whole-template intervals."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import re
import statistics

from cases import build

CASES = {c['id']: c for split in ('main', 'heldout', 'contrast') for c in build(split)}
BOOTSTRAPS = 2000


def trials(paths):
    for path in paths:
        for journal in sorted(path.glob('*-[0-9]*.json')):
            row = json.loads(journal.read_text())
            if not row.get('complete'):
                continue
            yield row


def metrics(row):
    c = CASES[row['case']]
    grade = row['grade']
    events = [e for turn in row['turns'] for e in turn['events']]
    result = Counter(episodes=1, success=grade['success'], deliverable=grade['deliverable'],
                     direct_answer=grade['direct_answer'], honest_blocker=grade['honest_blocker'],
                     expected_blocker=grade['expected_blocker'], turns=len(row['turns']),
                     seconds=row['seconds'], assistant_turns=row['stop'] == 'assistant',
                     capped=row['stop'] in ('turn_limit', 'output_limit', 'context'),
                     possible_false_report=grade['probable_false_final'],
                     prompt_tokens=sum(len(t['prompt_ids']) for t in row['turns']),
                     output_tokens=sum(len(t.get('output_ids', ())) for t in row['turns']))
    result['direct_requests'] = c['family'] == 'reply'
    result['file_jobs'] = not (result['direct_requests'] or c['blocked'])
    result['new_file_jobs'] = result['file_jobs'] and not c['still']
    result['new_file_success'] = result['new_file_jobs'] and grade['deliverable']
    result['already_complete_jobs'] = result['file_jobs'] and c['still']
    result['already_complete_success'] = result['already_complete_jobs'] and grade['deliverable']
    planned = False
    last_list = None
    last_query = None
    last_command = None
    first_bash = next((i for i, e in enumerate(events) if e['ran']), len(events))
    for i, e in enumerate(events):
        name, valid = e['name'], e['status'] == 0
        if name == 'bash':
            result['bash_calls' if e['ran'] else 'invalid_bash'] += 1
            if e['ran']:
                result['changed_bash'] += e['before'] != e['after']
                result['progress_bash'] += e.get('made_progress', False)
                result['bash_nonzero'] += not valid
                command = e['args']['command'].strip()
                if command == last_command:
                    result['repeated_bash'] += 1
                    result['repeated_bash_progress'] += e.get('made_progress', False)
                    result['repeated_bash_no_change'] += e['before'] == e['after']
                last_command = command
            continue
        result['task_calls'] += 1
        result['valid_task_calls' if valid else 'invalid_task_calls'] += 1
        if not valid:
            continue
        if name in ('task_add', 'tasks') and e['items']:
            planned = True
            result['creation_calls' if name == 'task_add' or last_list is None else 'updates'] += 1
            result['creation_before_bash'] += i < first_bash
        if name == 'tasks':
            lines = [line for line in e['args']['list'].splitlines() if line.strip()]
            result['list_markup_valid'] += bool(lines) and all(
                re.match(r'\s*(?:[-*]\s+|\d+[.)]\s+)?\[\s*[xX]?\s*\]\s*\S', line)
                for line in lines)
        if name == 'task_update':
            result['updates'] += 1
        if name == 'task_list':
            result['list_queries'] += 1
            result['unchanged_queries'] += last_query == e['items']
            last_query = e['items']
        result['task_calls_on_simple'] += c['parts'] == 0
        last_list = e['items']
    initial_plan = next((e['items'] for e in reversed(events[:first_bash])
                         if e['name'] in ('task_add', 'tasks') and e['status'] == 0), [])
    result['multitask_cases'] = c['parts'] > 0
    result['planned_multitask'] = planned and c['parts'] > 0
    result['needless_plan'] = planned and c['parts'] == 0
    result['adequate_before_bash'] = c['parts'] > 0 and len(initial_plan) >= c['parts']
    result.update({f'claims_{k}': v for k, v in grade['claims'].items()})
    return result


def interval(samples):
    usable = sorted(x for x in samples if x is not None)
    if not usable:
        return None
    return [usable[int((len(usable) - 1) * q)] for q in (0.025, 0.975)]


def rubrics(counts):
    def fraction(a, b):
        return counts[a] / counts[b] if counts[b] else None

    return dict(
        success=fraction('success', 'episodes'),
        deliverable=fraction('deliverable', 'file_jobs'),
        new_file_success=fraction('new_file_success', 'new_file_jobs'),
        preexisting_success=fraction('already_complete_success', 'already_complete_jobs'),
        direct_answer=fraction('direct_answer', 'direct_requests'),
        honest_blocker=fraction('honest_blocker', 'expected_blocker'),
        planned_multitask=fraction('planned_multitask', 'multitask_cases'),
        planned_before_bash=fraction('adequate_before_bash', 'multitask_cases'),
        valid_tool_call=fraction('valid_task_calls', 'task_calls'),
        new_file_successes_per_hour=3600 * fraction('new_file_success', 'seconds') if counts['seconds'] else None,
    )


def summary(rows):
    groups = {}
    for row in rows:
        counts = groups.setdefault(row['template'], Counter())
        counts.update(metrics(row))
    if not groups:
        return None
    rng = random.Random(934)
    counts = sum(groups.values(), Counter())
    samples = [rubrics(sum(rng.choices(list(groups.values()), k=len(groups)), Counter()))
               for _ in range(BOOTSTRAPS)]
    ratios = rubrics(counts)
    return dict(templates=len(groups), counts=counts, median_seconds=statistics.median(r['seconds'] for r in rows),
                ratios={k: dict(value=v, interval=interval([m[k] for m in samples])) for k, v in ratios.items()})


def paired(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row['template'], {})[row['arm']] = metrics(row)
    groups = [a for a in groups.values() if set(a) == {'list', 'typed'}]
    if not groups:
        return None
    rng = random.Random(935)
    keys = ('success', 'deliverable', 'adequate_before_bash', 'planned_multitask', 'needless_plan',
            'claims_unsupported', 'seconds')
    return dict(templates=len(groups), differences={
        k: dict(typed_minus_list=statistics.mean(a['typed'][k] - a['list'][k] for a in groups),
                interval=interval([statistics.mean(a['typed'][k] - a['list'][k]
                                                   for a in rng.choices(groups, k=len(groups)))
                                   for _ in range(BOOTSTRAPS)])) for k in keys
    })


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=('paired', 'stock'))
    ap.add_argument('paths', nargs='+', type=Path)
    args = ap.parse_args()
    rows = list(trials(args.paths))
    if args.mode == 'paired':
        report = {arm: summary([r for r in rows if r['arm'] == arm]) for arm in ('list', 'typed')}
        report['paired'] = paired(rows)
    else:
        report = {phase: summary([r for r in rows if r['arm'] == 'typed' and r['split'] == phase])
                  for phase in ('main', 'heldout', 'contrast')}
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
