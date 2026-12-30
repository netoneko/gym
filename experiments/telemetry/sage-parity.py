#!/usr/bin/env python3
"""Compare Sage v0, stats off, logit stats, and logit plus residual stats."""
import argparse
import json
import os
from pathlib import Path
from statistics import median
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("baseline", type=Path)
p.add_argument("sage", type=Path)
p.add_argument("model", type=Path)
p.add_argument("--blocks", default="15,19")
p.add_argument("--gpu-layers", type=int, default=0)
p.add_argument("--pairs", type=int, default=8)
p.add_argument("--fixtures", type=Path, default=Path("evidence/sage-v0/fixtures.json"))
p.add_argument("--case-limit", type=int)
args = p.parse_args()
cases = json.loads(args.fixtures.read_text())[:args.case_limit]
configs = {
    "v0": (args.baseline, []),
    "off": (args.sage, []),
    "logits": (args.sage, ["--stats"]),
    "states": (args.sage, ["--stats", "--blocks", args.blocks]),
}


def run(mode, case):
    binary, flags = configs[mode]
    env = dict(os.environ)
    if mode == "v0" and "SAGE_BASELINE_LIB" in env:
        env["LD_LIBRARY_PATH"] = env["SAGE_BASELINE_LIB"]
    result = subprocess.run(
        [binary, args.model, "--ids", "--count", "64", "--ctx", "2048",
         "--batch", "256", "--ubatch", "128", "--threads", "4", "--ignore-eog",
         "--gpu-layers", str(args.gpu_layers), *flags],
        input=json.dumps(case["tokens"]), stdout=subprocess.PIPE, text=True, env=env, check=True,
    )
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    if mode in {"logits", "states"}:
        assert len(rows) == 3 and rows[2]["output_tokens"] == len(rows[0])
    if mode == "states":
        for point in ("prompt", "end"):
            assert len(rows[2]["states"][point]) == len(args.blocks.split(","))
    return rows[0], rows[1]


def compare(case, order):
    results = {mode: run(mode, case) for mode in order}
    assert all(ids == results[order[0]][0] for ids, _ in results.values()), (case["case"], order)
    return {mode: numbers for mode, (_, numbers) in results.items()}


for case in cases:
    compare(case, list(configs))
    print(json.dumps({"case": case["case"], "parity_ids": 64, "modes": list(configs)}), flush=True)

pairs = []
for i in range(args.pairs):
    order = ["v0", "off", "logits", "states"]
    order = order[i % 4:] + order[:i % 4]
    if i % 2:
        order.reverse()
    times = compare(cases[0], order)
    pairs.append(times)
    print(json.dumps({"pair": i + 1, "order": order, "times": times}), flush=True)
if pairs:
    measurements = ("prefill_ms", "decode_ms", "tokens_per_second", "peak_rss_kib")
    print(json.dumps({
        "medians": {mode: {k: median(pair[mode][k] for pair in pairs) for k in measurements}
                    for mode in configs},
        "paired_off_change_pct": {
            k: [round(100 * (pair["off"][k] / pair["v0"][k] - 1), 2) for pair in pairs]
            for k in measurements},
    }))
