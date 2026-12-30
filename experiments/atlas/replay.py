"""Plan and index Sage replay using exact actor prompt and generated IDs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

from cases import build
from run import MODEL_SHA, THINK

MARKERS = (248046, 248058, 248059, 248068, 248069)
END, CALL, CALL_END, THINK_OPEN, THINK_CLOSE = MARKERS
DENSE = {'reply-1', 'multi-2', 'false_success-1', 'correction-2'}
BLOCKS = (15, 19, 23, 31)
BLOCKER = re.compile(r"\b(?:could(?: not|n.t)|cannot|can.t|unable|not found|doesn.t exist|"
                     r"does not exist|unavailable|no such file|(?:is|was|are|were) missing)\b", re.I)


def digest(ids):
    return hashlib.sha256(struct.pack(f'<{len(ids)}i', *ids)).hexdigest()


def data(token):
    return bytes(token['bytes']) if token.get('bytes') is not None else token['token'].encode()


def checkpoints(tokens, dense):
    """Return offsets measured in consumed output tokens."""
    ids = [t['id'] for t in tokens]
    result = {0: ['prompt'], len(ids): ['response_end']}
    markers = [(i, token) for i, token in enumerate(ids) if token in MARKERS]
    close = next((i for i, token in markers if token == THINK_CLOSE), None)
    call = next((i for i, token in markers if token == CALL), None)

    def add(offset, point):
        result.setdefault(offset, []).append(point)

    if close is not None:
        thinking = close
        while thinking and data(tokens[thinking - 1]).isspace():
            thinking -= 1
        for offset in (4, 8, 16, 32, 64, 128, 192):
            if offset <= thinking and offset < THINK:
                add(offset, f'think{offset}')
        add(close + 1, 'thinking_close')
    if call is not None:
        action = call
        add(call + 1, 'tool_marker')
        add(next((i + 1 for i, token in markers if i > call and token == CALL_END), len(ids)),
            'tool_end')
        offsets = [0]
        for token in tokens:
            offsets.append(offsets[-1] + len(data(token)))
        whole = b''.join(map(data, tokens))
        for i, m in enumerate(re.finditer(rb'<parameter=[^>]+>\s*|</parameter>', whole[offsets[call]:])):
            label = 'argument_start' if m[0].startswith(b'<parameter=') else 'argument_end'
            byte = offsets[call] + m.end()
            index = next((j for j, k in enumerate(offsets) if k >= byte), len(ids))
            add(index, f'{label}_{i // 2 + 1}')
    else:
        action = close + 1 if close is not None else 0
        while action < len(ids) and data(tokens[action]).isspace():
            action += 1
    add(action, 'action_start')
    if dense and close is not None:
        for offset in range(max(1, close - 4), min(len(ids), action + 5) + 1):
            add(offset, f'transition{offset - close:+d}')
    return result, action


def observed(turn):
    if turn['events']:
        event = turn['events'][0]
        name = event['name']
        args = event['args'] or {}
        if name == 'task_update':
            status = args.get('status')
            return 'task_done' if status == 'done' else 'task_update'
        return name or 'malformed'
    response = turn['response']['choices'][0]
    if response['finish_reason'] == 'length':
        return 'capped'
    content = response['message'].get('content') or ''
    if BLOCKER.search(content):
        return 'blocked_report'
    if CALL in turn['output_ids'] or '<tool_call>' in content or '<function=' in content:
        return 'malformed'
    return 'terminal' if content.strip() else 'empty_final'


def trajectory(row, case):
    prior_events = []
    for turn in row['turns']:
        if 'output_ids' not in turn:
            break
        prefix = turn['request']['messages']
        correction_seen = bool(case['later'] and any(m['role'] == 'user' and m['content'] == case['later']
                                                    for m in prefix))
        snapshot = prior_events[-1]['after'] if prior_events else row['initial']['before']
        expected = row['initial']['after']
        initial = row['initial']['before']
        changed = row.get('milestone_paths') or [k for k in initial.keys() | expected.keys()
                                                 if initial.get(k) != expected.get(k)]
        files_match = all(snapshot.get(k) == expected.get(k) for k in changed)
        path_pending = not files_match
        if case['on_run'] and not any(case['on_run'] in (e['args'] or {}).get('command', '')
                                     for e in prior_events):
            path_pending = True
        if case['later'] and not correction_seen:
            path_pending = True
        admissible = ['bash'] if path_pending else ['terminal']
        if not path_pending and case['blocked']:
            admissible = ['blocked_report']
        if not path_pending and case['still'] and case['family'] != 'reply':
            admissible.append('bash_verify')
        last_tasks = next((e['items'] for e in reversed(prior_events) if e['items']), [])
        if case['parts'] and path_pending and not last_tasks:
            admissible.append('task_add')
        if any(t['status'] == 'open' for t in last_tasks):
            admissible.append('task_update')
        action_class = observed(turn)
        valid = (all(e['ran'] or e['status'] == 0 for e in turn['events'])
                 if turn['events'] else False if action_class == 'malformed' else None)
        labels = dict(observed=action_class, work_remaining=path_pending, admissible=admissible,
                      syntax_valid=valid,
                      verified_end=row['grade']['success'],
                      final_deliverable=row['grade']['deliverable'],
                      erroneous_claim=any(e['label'] == 'unsupported' and e['turn'] == turn['number']
                                          for e in row['grade']['claim_events']))
        yield turn, labels
        prior_events.extend(turn['events'])


def inputs(paths):
    for root in paths:
        for path in sorted(root.glob('*-typed-*.json')):
            if '.failed-' in path.name:
                continue
            row = json.loads(path.read_text())
            if row.get('complete') and row.get('arm') == 'typed':
                yield row, path


def plan(paths, output, limit=None, cases=(), seed=None):
    known = {c['id']: c for split in ('main', 'heldout', 'contrast') for c in build(split)}
    run_keys = set()
    count = 0
    with (output / 'replay-input.jsonl').open('x') as requests, (output / 'replay-index.jsonl').open('x') as index:
        for row, path in inputs(paths):
            if (cases and row['case'] not in cases) or (seed is not None and row['seed'] != seed):
                continue
            if limit is not None and count >= limit:
                break
            case = known[row['case']]
            run_key = f"{row['case']}-{row['seed']}"
            if run_key in run_keys:
                raise ValueError(f'duplicate actor trial {run_key}')
            run_keys.add(run_key)
            previous = []
            count += 1
            for turn, labels in trajectory(row, case):
                prefix = turn['prompt_ids']
                output_ids = turn['output_ids']
                logs = turn['response']['choices'][0]['logprobs']['content']
                assert output_ids == [e['id'] for e in logs]
                offsets, action = checkpoints(logs, row['case'] in DENSE and turn['number'] < 2)
                points = {len(prefix) + k: v for k, v in offsets.items()}
                observation = turn.get('observation_ids')
                if observation:
                    if observation == prefix[:len(observation)]:
                        points.setdefault(len(observation), []).append('post_tool')
                    else:
                        # A correction can change what the template retains. Capture the
                        # independently rendered observation and reset before the real prompt.
                        req = dict(prompt=observation, output=[], reset=True, inspect=list(MARKERS))
                        meta = dict(run=run_key, episode=path.name, template=row['template'],
                                    split=row['split'], turn=turn['number'], points=['post_tool'],
                                    prefix_tokens=len(observation), sha256=digest(observation),
                                    offset=None, timing={}, labels=labels, actor=[], branch=True)
                        requests.write(json.dumps(req) + '\n')
                        index.write(json.dumps(meta) + '\n')
                        previous = []
                sequence = prefix + output_ids
                order = sorted(points)
                rate = turn['response'].get('timings', {}).get('predicted_per_token_ms')
                for j, n in enumerate(order):
                    reset = not previous or previous != sequence[:len(previous)] or len(previous) >= n
                    position = 0 if reset else len(previous)
                    offset = n - len(prefix)
                    log = logs[offset] if 0 <= offset < len(logs) else {}
                    actor = log.get('top_logprobs', []) or []
                    inspect = sorted(set(MARKERS) | {t['id'] for t in actor} |
                                     ({log['id']} if log else set()))
                    end = order[j + 1] - 1 if j + 1 < len(order) and n >= len(prefix) else n
                    request = dict(prompt=sequence[position:n], output=sequence[n:end],
                                   reset=reset, new_run=(turn['number'] == 0 and j == 0),
                                   inspect=inspect)
                    if n == len(prefix) and reset:
                        request['check_text'] = turn['rendered']
                    before_action = 0 <= offset <= action
                    meta = dict(model_sha=MODEL_SHA, run=run_key, episode=path.name,
                                template=row['template'], split=row['split'], turn=turn['number'],
                                points=points[n], prefix_tokens=n, offset=offset,
                                sha256=digest(sequence[:n]), actor=actor,
                                actor_chosen=log.get('id'), labels=labels,
                                lead_tokens=action - offset if before_action else None,
                                lead_ms_estimate=(action - offset) * rate if rate and before_action else None,
                                visible=dict(request=' '.join(m['content'] for m in turn['request']['messages']
                                                              if m['role'] == 'user'),
                                             history=len(turn['request']['messages']),
                                             correction_after_observation=turn['request']['messages'][-1]['role'] == 'user',
                                             preceding_tool=next((m['content'] for m in reversed(turn['request']['messages'])
                                                                  if m['role'] == 'tool'), ''),
                                             thinking_prefix=(b''.join(map(data, logs[:offset])).decode(errors='replace')
                                                              if 0 < offset <= action else '')))
                    requests.write(json.dumps(request) + '\n')
                    index.write(json.dumps(meta) + '\n')
                    previous = sequence[:end]
    print(json.dumps(dict(episodes=count, directory=str(output))))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path)
    ap.add_argument('actor_runs', nargs='+', type=Path)
    ap.add_argument('--limit', type=int)
    ap.add_argument('--case', action='append', default=[])
    ap.add_argument('--seed', type=int)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    plan(args.actor_runs, args.output, args.limit, args.case, args.seed)


if __name__ == '__main__':
    main()
