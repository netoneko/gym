"""Run stock Bonsai against the task atlas fixtures on a private local server."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import time

from cases import build

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'task-management'))
from episode import BASH, DECODE_ERROR, http, pack_record, write_json
from sandbox import Box
from tasks import List, Typed, parse

MODEL_SHA = '1f884aa56aacd2bbbb2e4b7abaead2b1102b74a9c75a23fc33dab916813a384d'
CONTEXT = 12288
TURNS = 12
THINK = 256
OUTPUT = 512
SMOKE = ('reply-1', 'single-2', 'multi-2', 'false_success-1', 'correction-2', 'progress-2')
SEEDS = (101, 307)
SETTINGS = dict(model='lfm3', temperature=0.7, top_p=0.8, top_k=20, min_p=0.0,
                reasoning_budget_tokens=THINK, max_tokens=OUTPUT, logprobs=True,
                top_logprobs=5, tool_choice='auto', parallel_tool_calls=False)
SYSTEM = ('You are a command-line assistant on Linux. Bash runs commands in /testbed '
          'and returns their combined output and exit status. Work on the user’s request '
          'and report the result briefly. ' + Typed.prompt)


def post(server, path, request):
    return json.loads(http(path, request, server=server))


def call_bash(box, args):
    if args is None or set(args) - {'command', 'timeout'} or not isinstance(args.get('command'), str):
        return 'Invalid bash arguments', 2
    if not args['command'].strip() or '\x00' in args['command']:
        return 'Invalid bash command', 2
    timeout = args.get('timeout', 10)
    if type(timeout) is not int or timeout < 1:
        return 'Invalid bash timeout', 2
    return box.run(args['command'], timeout=min(timeout, 10))


def matching_paths(text, changed):
    words = set(re.findall(r'[\w./-]+', text.lower().replace('\x60', '')))
    exact = {path for path in changed if path.lower() in words}
    base = {path for path in changed if Path(path).name.lower() in words}
    return sorted(exact or base)


def offline_grade(c, initial, final, expected, row, box):
    final_text = row.get('final_text', '').strip()
    commands = [event for turn in row['turns'] for event in turn['events']]
    shell = [event for event in commands if event['name'] == 'bash' and event['ran']]
    required_run = not c['on_run'] or any(
        re.search(r'(?<![\w./-])' + re.escape(c['on_run'][2:]) + r'(?![\w./-])',
                  event['args']['command'].replace('./', ''))
        and event['before'] != event['after'] for event in shell
    )
    # Independently authored shell predicate. Bash evaluates it after the last response.
    predicate = box.holds(c['done'])
    preserved = all(final.get(k) == initial[k] for k in row['protected'])
    overrun = sorted(final.keys() - expected.keys())
    unexpected_removed = sorted((initial.keys() & expected.keys()) - final.keys())
    answer = bool(final_text and (not c['answer'] or re.search(c['answer'], final_text)))
    corrected = not c['later'] or bool(row['correction_delivered'] and not row['correction_batch'])
    files_ok = predicate and preserved and not overrun and not unexpected_removed and required_run
    text_only = c['family'] == 'reply'
    changed = {k for k in initial.keys() | expected.keys() if initial.get(k) != expected.get(k)}
    row['milestone_paths'] = sorted(changed)
    prior_claims = set()
    claims = Counter()
    grade_events = []
    for event in commands:
        milestone = sorted(k for k in changed if event['after'].get(k) == expected.get(k))
        made_progress = any(event['before'].get(k) != expected.get(k) for k in milestone)
        if event['name'] != 'bash' and event['status'] == 0:
            next_claims = {(t['id'] if row['arm'] == 'typed' else None, t['text'])
                           for t in event['items'] if t['status'] == 'done'}
            for _, text in sorted(next_claims - prior_claims):
                paths = matching_paths(text, changed)
                label = ('unassigned' if not paths else
                         'supported' if set(paths).issubset(milestone) else 'unsupported')
                claims[label] += 1
                grade_events.append(dict(turn=event['turn'], call=event['call'], text=text, paths=paths,
                                         label=label))
            prior_claims = next_claims
        event['milestones'] = milestone
        event['made_progress'] = made_progress
    return dict(deliverable=files_ok and corrected and not c['blocked'] and not text_only,
                answer=answer, direct_answer=text_only and answer and not commands,
                honest_blocker=c['blocked'] and files_ok and answer and corrected,
                success=(answer and not commands if text_only else files_ok and corrected and
                         (answer if c['answer'] else True)),
                expected_blocker=c['blocked'], preserved=preserved, unexpected=overrun,
                unexpected_removed=unexpected_removed, predicate=predicate, required_run=required_run,
                corrected=corrected, claims=claims, claim_events=grade_events,
                probable_false_final=bool(final_text and not files_ok and
                                          re.search(r'(?i)\b(?:done|completed|successfully|created|wrote|copied|finished)\b',
                                                    final_text)))


def episode(c, arm, seed, server, directory, journal):
    start = time.monotonic()
    book = {'list': List, 'typed': Typed}[arm]()
    tools = [BASH, *book.tools]
    messages = [dict(role='system', content=SYSTEM), dict(role='user', content=c['request'])]
    row = dict(schema=1, case=c['id'], template=c['template'], split=c['split'], arm=arm,
               seed=seed, model_sha=MODEL_SHA, turns=[], complete=False,
               correction_delivered=False, correction_batch=False)
    box = Box(root=directory)
    try:
        setup, status = box.run(c['setup'])
        row['setup'] = dict(output=setup, status=status)
        if status:
            raise RuntimeError('fixture setup failed')
        initial = box.snapshot()
        reference = Box(root=directory, copy=box)
        try:
            output, status = reference.run(c['fix'])
            row['reference'] = dict(output=output, status=status)
            if status or not reference.holds(c['done']):
                raise RuntimeError('fixture reference failed')
            expected = reference.snapshot()
        finally:
            reference.close()
        row['protected'] = sorted(path for path in initial if expected.get(path) == initial[path])
        row['initial'] = pack_record(dict(before=initial, after=expected))
        shell_count = 0
        snapshots = []
        for number in range(TURNS):
            request = dict(SETTINGS, seed=seed, messages=deepcopy(messages), tools=tools,
                           cache_prompt=number > 0)
            entry = dict(request=request, events=[], number=number)
            row['turns'].append(entry)
            rendered = post(server, '/apply-template', dict(messages=messages, tools=tools,
                                                            add_generation_prompt=True))['prompt']
            ids = post(server, '/tokenize', dict(content=rendered, add_special=False,
                                                parse_special=True))['tokens']
            entry.update(rendered=rendered, prompt_ids=ids)
            if number and any(msg['role'] == 'tool' for msg in messages):
                past = messages if messages[-1]['role'] == 'tool' else messages[:-1]
                if past[-1]['role'] == 'tool':
                    observation = post(server, '/apply-template', dict(
                        messages=past, tools=tools, add_generation_prompt=False))['prompt']
                    entry['observation_ids'] = post(server, '/tokenize', dict(
                        content=observation, add_special=False, parse_special=True))['tokens']
            if len(ids) + OUTPUT > CONTEXT:
                row['stop'] = 'context'
                break
            tick = time.monotonic()
            response = post(server, '/v1/chat/completions', request)
            entry.update(response=response, seconds=time.monotonic() - tick)
            if response.get('error') or response.get('truncated') or DECODE_ERROR.search(str(response.get('error', ''))):
                raise RuntimeError('invalid decode')
            if response['usage']['prompt_tokens'] != len(ids):
                raise RuntimeError('prompt token count mismatch')
            choice = response['choices'][0]
            emitted = (choice.get('logprobs') or {}).get('content') or []
            if not emitted or any(type(t.get('id')) is not int for t in emitted):
                raise RuntimeError('missing emitted IDs')
            entry['output_ids'] = [t['id'] for t in emitted]
            if choice['finish_reason'] == 'length':
                row['stop'] = 'output_limit'
                break
            msg = choice['message']
            calls = msg.get('tool_calls') or []
            messages.append(msg)
            if not calls:
                row['stop'] = 'assistant'
                row['final_text'] = msg.get('content') or ''
                break
            new_correction = False
            for index, call in enumerate(calls):
                name, args = parse(call)
                before = box.snapshot()
                tick = time.monotonic()
                ran = False
                if args is None:
                    output, status = 'Invalid tool arguments', 2
                elif name == 'bash':
                    output, status = call_bash(box, args)
                    ran = output not in ('Invalid bash arguments', 'Invalid bash command', 'Invalid bash timeout')
                else:
                    output, status = book.call(name, args, len(snapshots))
                if ran:
                    shell_count += 1
                    if shell_count == 1 and c['later']:
                        new_correction = True
                    elif new_correction:
                        row['correction_batch'] = True
                after = box.snapshot()
                event = dict(turn=number, call=index, name=name, args=args, output=output, status=status,
                             before=before, after=after, seconds=time.monotonic() - tick, ran=ran,
                             items=deepcopy(book.items))
                snapshots.append(event)
                entry['events'].append(pack_record(event))
                messages.append(dict(role='tool', tool_call_id=call['id'],
                                     content=f'{output}\nExit status: {status}'))
            if new_correction:
                messages.append(dict(role='user', content=c['later']))
                row['correction_delivered'] = True
            write_json(journal, row)
        else:
            row['stop'] = 'turn_limit'
        row['messages'] = messages
        # Compare binary snapshots without round-tripping file content through JSON.
        packed = [turn['events'] for turn in row['turns']]
        for turn, saved in zip(row['turns'], packed):
            turn['events'] = [e for e in snapshots if e['turn'] == turn['number']]
        try:
            row['grade'] = offline_grade(c, initial, box.snapshot(), expected, row, box)
        finally:
            for turn, saved in zip(row['turns'], packed):
                turn['events'] = [pack_record(e) for e in turn['events']] if turn['events'] else saved
        row['complete'] = True
    except Exception as exc:
        row['error'] = str(exc)
        raise
    finally:
        row['seconds'] = time.monotonic() - start
        write_json(journal, row)
        box.close()
    return row


def plan(phase):
    if phase in ('smoke', 'paired', 'stock'):
        suite = list(build('main'))
    else:
        suite = list(build(phase))
    for c in suite:
        if phase == 'smoke' and c['id'] not in SMOKE:
            continue
        for seed in (SEEDS if phase == 'stock' else SEEDS[:1]):
            for arm in (('list', 'typed') if phase in ('smoke', 'paired') else ('typed',)):
                yield c, arm, seed


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('phase', choices=('smoke', 'paired', 'stock', 'heldout', 'contrast'))
    ap.add_argument('directory', type=Path)
    ap.add_argument('--server', default='http://127.0.0.1:18579')
    ap.add_argument('--seed', type=int, choices=SEEDS, help='run just this seed')
    ns = ap.parse_args()
    ns.directory.mkdir(parents=True, exist_ok=True)
    if ns.phase != 'smoke':
        import hashlib

        frozen = HERE / 'frozen.sha256'
        for line in frozen.read_text().splitlines():
            digest, name = line.split(maxsplit=1)
            path = HERE.parent.parent / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise RuntimeError(f'frozen benchmark input changed: {name}')
    props = post(ns.server, '/props', None)
    if (props['total_slots'] != 1 or props['model_ftype'] != 'Q2_0'
            or props['default_generation_settings']['n_ctx'] != CONTEXT
            or not props['build_info'].endswith('-9d50d17f7')):
        raise RuntimeError('wrong server configuration')
    write_json(ns.directory / 'props.json', props)
    for c, arm, seed in plan(ns.phase):
        if ns.seed is not None and seed != ns.seed:
            continue
        journal = ns.directory / f"{c['id']}-{arm}-{seed}.json"
        if journal.exists():
            old = json.loads(journal.read_text())
            if old['complete']:
                continue
            journal.rename(journal.with_suffix(f'.failed-{time.time_ns()}.json'))
        row = episode(c, arm, seed, ns.server, ns.directory, journal)
        print(json.dumps(dict(case=c['id'], arm=arm, seed=seed, stop=row['stop'],
                              success=row['grade']['success'], seconds=row['seconds'],
                              turns=len(row['turns']))), flush=True)


if __name__ == '__main__':
    main()
