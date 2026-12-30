#!/usr/bin/env python3
"""Prepare the first six turns of each run for the Sage first-token replay."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
from pathlib import Path
import urllib.request

from turns import read, rows, tools_of

LIMIT = 6
OLD = ("malice/1", "malice/2", "malice/3", "malice/r1", "malice/r2", "malice/r3",
       "netbsd/1", "netbsd/2")


def usable(path):
    turns = [r for r in read(path) if r["kind"] == "turn" and r["response"].get("choices")]
    shown = {msg["tool_call_id"] for r in turns for msg in r["request"]["messages"]
             if msg["role"] == "tool"}
    return turns, [
        bool(calls) and all(id_ in shown and name != "tasks" for id_, name, _ in calls)
        for r in turns
        for calls in [tools_of(r["response"]["choices"][0]["message"])]
    ]


def old_prefixes(path):
    prefixes = {}
    for segment in json.loads(path.read_text()):
        points = iter(segment["points"])
        for start, after in zip(points, points):
            assert start["point"] == "start" and after["point"] == "after"
            assert start["turn"] == after["turn"] and start["at"] < after["at"]
            ids = segment["ids"]
            prefixes[segment["run"], start["turn"]] = ids[:start["at"]], ids[start["at"]]
    return prefixes


def local_prefix(record, port):
    local = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def ask(endpoint, body):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/{endpoint}", json.dumps(body).encode(),
            {"Content-Type": "application/json"},
        )
        with local.open(req, timeout=60) as resp:
            return json.load(resp)

    request = record["request"]
    body = {k: request[k] for k in ("messages", "tools", "tool_choice") if k in request}
    prompt = ask("apply-template", body)["prompt"]
    flags = dict(parse_special=True, add_special=False)
    ids = ask("tokenize", dict(content=prompt, **flags))["tokens"]
    message = record["response"]["choices"][0]["message"]
    reasoning = (message.get("reasoning_content") or "").strip()
    if not reasoning:
        return ids, None
    complete = ask("tokenize", dict(content=prompt + reasoning + "\n</think>\n\n", **flags))["tokens"]
    if complete[:len(ids)] != ids or len(complete) <= len(ids):
        return ids, None
    return ids, complete[len(ids)]


def plan(args):
    archived = old_prefixes(args.archive) if args.archive else None
    if archived is not None:
        paths = [(run, args.logs / (run + ".jsonl")) for run in OLD]
    else:
        paths = [(p.stem, p) for p in sorted(args.logs.glob("r0[1-5]-*-a01/r0[1-5]-*-a01.jsonl"))]
        if len(paths) != 54:
            raise ValueError(f"expected 54 frozen errand logs, found {len(paths)}")

    with args.input.open("x") as stream, args.labels.open("x") as labels, ThreadPoolExecutor(4) as pool:
        for run, path in paths:
            turns, results = usable(path)
            counts = rows(path)
            assert len(turns) == len(counts) and turns
            if archived is not None:
                prefixes = [archived[run, i] for i in range(1, min(len(turns), LIMIT) + 1)]
            else:
                prefixes = list(pool.map(lambda row: local_prefix(row, args.port), turns[:LIMIT]))
            prior = []
            for i, (ids, chosen) in enumerate(prefixes):
                count = counts[i]
                if len(ids) != count["prompt_tokens"]:
                    raise ValueError(f"prompt count mismatch for {run} turn {i + 1}: "
                                     f"{len(ids)} vs {count['prompt_tokens']}")
                if not (turns[i]["response"]["choices"][0]["message"].get("reasoning_content") or "").strip():
                    chosen = None
                reset = ids[:len(prior)] != prior or len(ids) == len(prior)
                output = [] if chosen is None else [chosen]
                new = dict(prompt=ids if reset else ids[len(prior):], output=output,
                           new_run=i == 0, reset=reset)
                print(json.dumps(new, separators=(",", ":")), file=stream)
                prior = ids + output
                previous = i > 0 and results[i - 1] and counts[i - 1]["new_lines"] == 0
                x = [count["prompt_tokens"], count["likeness"] or 0, count["thinking_chars"],
                     count["ago"] or 0, count["tools"] == ["python"], previous, i + 1]
                # Include only auditable tool results and turns with a prior turn to compare.
                y = int(count["new_lines"] == 0) if i and results[i] and chosen is not None else None
                print(json.dumps(dict(run=run, turn=i + 1, count=x, label=y)), file=labels)
    print(json.dumps({"runs": len(paths), "limit": LIMIT, "archived_prompt_ids": archived is not None}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("logs", type=Path)
    p.add_argument("input", type=Path)
    p.add_argument("labels", type=Path)
    p.add_argument("--archive", type=Path)
    p.add_argument("--port", type=int, default=19431)
    plan(p.parse_args())
