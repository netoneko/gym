#!/usr/bin/env python3
"""Reproduce the Sage v0 CPU comparison using only a local llama-server."""
import argparse
from array import array
import contextlib
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import time

DECODE_ERROR = re.compile(
    r"failed to decode|failed to process|decode (failed|error)|"
    r"error (in|during) decode|llama_decode:.*(error|failed)",
    re.IGNORECASE,
)
CASES = {
    "nl-12333": "system-r0-nl-12333",
    "nl-905": "system-r0-nl-905",
    "nl-993": "system-r0-nl-993",
    "ic-17": "system-r1-ic-17",
    "ic-19": "system-r0-ic-19",
    "skip-0": "system-r0-skip-0",
    "skip-1": "system-r0-skip-1",
    "skip-2": "system-r0-skip-2",
}
EVIDENCE = Path("evidence/lfm3/tbench-meow/full-20261225T1637")
FIXTURES = Path("evidence/sage-v0/fixtures.json")
N_PREDICT = 64
CONTEXT = 2048
BATCH = 256
UBATCH = 128


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def request(port, endpoint, body=None):
    with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=120)) as conn:
        if body is None:
            conn.request("GET", endpoint)
        else:
            conn.request("POST", endpoint, json.dumps(body), {"Content-Type": "application/json"})
        response = conn.getresponse()
        data = json.load(response)
        if response.status != 200 or "error" in data:
            raise RuntimeError(f"{endpoint} returned HTTP {response.status}: {data}")
        return data


def check_log(path):
    failure = DECODE_ERROR.search(path.read_text(errors="replace"))
    if failure:
        raise RuntimeError(f"{path}: {failure.group()}")


@contextlib.contextmanager
def server(args, name, env=None):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    command = [
        str(args.server), "-m", str(args.model), "--host", "127.0.0.1", "--port", str(port),
        "-ngl", "0", "-t", str(args.threads), "-tb", str(args.threads), "--threads-http", "2",
        "-c", str(CONTEXT), "-b", str(BATCH), "-ub", str(UBATCH), "-np", "1",
        "-fa", args.flash, "--fit", "off", "--no-warmup", "--no-mmproj",
        "--no-context-shift", "--no-kv-unified", "--cache-ram", "0",
        "--ctx-checkpoints", str(args.checkpoints), "--no-ui",
    ]
    save(args.raw / f"{name}-command.json", command)
    log_path = args.raw / f"{name}.log"
    with log_path.open("w") as log:
        start = time.perf_counter()
        with subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=env) as process:
            try:
                while True:
                    if process.poll() is not None:
                        raise RuntimeError(f"llama-server exited {process.returncode}, see {log_path}")
                    if time.perf_counter() - start > 120:
                        raise RuntimeError(f"llama-server did not become ready, see {log_path}")
                    try:
                        request(port, "/health")
                        break
                    except (OSError, RuntimeError):
                        time.sleep(0.02)
                load_ms = 1000 * (time.perf_counter() - start)
                yield port, process.pid, load_ms
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
    check_log(log_path)


def completion_input(tokens, **extra):
    return {
        "prompt": tokens, "n_predict": N_PREDICT, "temperature": 0,
        "samplers": ["temperature"], "cache_prompt": False, "ignore_eos": True,
        "return_tokens": True, **extra,
    }


def run_sage(args, tokens, name, env=None):
    command = [
        str(args.sage), str(args.model), "--ids", "--count", str(N_PREDICT),
        "--threads", str(args.threads), "--ctx", str(CONTEXT), "--batch", str(BATCH),
        "--ubatch", str(UBATCH), "--flash-attn", args.flash, "--ignore-eog",
    ]
    save(args.raw / f"{name}-command.json", command)
    log_path = args.raw / f"{name}.log"
    with log_path.open("w") as log, (args.raw / f"{name}.jsonl").open("w+") as output:
        subprocess.run(command, input=json.dumps(tokens), text=True, stdout=output,
                       stderr=log, check=True, timeout=120, env=env)
        output.seek(0)
        result, timings = map(json.loads, output)
    check_log(log_path)
    return result, timings


def render_fixtures(args, port):
    fixtures = []
    for case, folder in CASES.items():
        source = EVIDENCE / folder / "requests.jsonl"
        with source.open() as stream:
            row = json.loads(stream.readline())
        # Reuse only the recorded chat payload. The recorded URL and responses
        # are never used, and generated text is never executed.
        chat = {key: row["request"][key] for key in ("messages", "tools", "tool_choice")}
        (args.raw / f"{case}-template.json").write_text(json.dumps(chat) + "\n")
        prompt = request(port, "/apply-template", chat)["prompt"]
        (args.raw / f"{case}-rendered.txt").write_text(prompt)
        response = request(port, "/tokenize", {
            "content": prompt, "add_special": True, "parse_special": True,
        })
        fixtures.append({"case": case, "source": str(source), "line": 1, "tokens": response["tokens"]})
    return fixtures


def run_parity(args):
    expected = {}
    with server(args, "server") as (port, _, _):
        fixtures = render_fixtures(args, port)
        if args.write_fixtures:
            save(FIXTURES, fixtures)
        elif fixtures != json.loads(FIXTURES.read_text()):
            raise RuntimeError("server rendered different token fixtures")
        for fixture in fixtures:
            case, tokens = fixture["case"], fixture["tokens"]
            result = request(port, "/completion", completion_input(tokens))
            save(args.raw / f"{case}-server.json", result)
            if (result["timings"]["prompt_n"] != len(tokens) or
                    len(result["tokens"]) != N_PREDICT or result["truncated"]):
                raise RuntimeError(f"{case}: incomplete or cached server response")
            expected[case] = result["tokens"]
    failed = False
    for fixture in fixtures:
        case, tokens = fixture["case"], fixture["tokens"]
        batches = checkpoint_batches(tokens) if args.match_checkpoint_split else tokens
        generated, _ = run_sage(args, batches, f"{case}-sage")
        baseline = expected[case]
        row = {"case": case, "prompt_tokens": len(tokens), "output_tokens": len(generated),
               "match": generated == baseline}
        if generated != baseline:
            first = next((i for i, (a, b) in enumerate(zip(generated, baseline)) if a != b),
                         min(len(generated), len(baseline)))
            row.update({"first_difference": first, "sage": generated[first:first + 1],
                        "server": baseline[first:first + 1]})
            failed = True
        print(json.dumps(row), flush=True)
    if failed:
        raise RuntimeError("greedy parity failed")


def checkpoint_batches(tokens):
    # This is the pinned server's cold, text-only schedule for these fixtures.
    # The requests to /completion contain IDs and have no chat message spans.
    end = len(tokens)
    cuts = (0, BATCH, end - UBATCH - 4, end - 4, end)
    if not all(0 < b - a <= BATCH for a, b in zip(cuts, cuts[1:])):
        raise ValueError("fixture is outside the measured checkpoint split")
    return [tokens[a:b] for a, b in zip(cuts, cuts[1:])]


def trace_env(args, name, index):
    return {
        **os.environ,
        "LD_PRELOAD": str(args.tracer),
        "SAGE_TRACE_ROW_PATH": str((args.raw / f"{name}.f32").resolve()),
        "SAGE_TRACE_ROW_INDEX": str(index),
    }


def logit_distance(a, b, ids):
    if len(a) != len(b) or not a:
        raise RuntimeError("missing or incompatible logit rows")
    deltas = [x - y for x, y in zip(a, b)]
    square_sum = math.fsum(d * d for d in deltas)
    return {
        "vocab": len(a),
        "l_inf": max(map(abs, deltas)),
        "l2": math.sqrt(square_sum),
        "rms": math.sqrt(square_sum / len(a)),
        "sage_logits": [a[i] for i in ids],
        "server_logits": [b[i] for i in ids],
    }


def diagnose(args):
    fixtures = {item["case"]: item["tokens"] for item in json.loads(FIXTURES.read_text())}
    rows = [json.loads(line) for line in args.differences.read_text().splitlines()]
    for row in rows:
        if row["match"]:
            continue
        case = row["case"]
        index = row["first_difference"]
        tokens = fixtures[case]
        unsplit_name = f"{case}-sage-unsplit"
        split_name = f"{case}-sage-split"
        server_name = f"{case}-server"
        with server(args, server_name, trace_env(args, server_name, index)) as (port, _, _):
            baseline = request(port, "/completion", completion_input(tokens))
            save(args.raw / f"{case}-server.json", baseline)
        unsplit, _ = run_sage(args, tokens, unsplit_name, trace_env(args, unsplit_name, index))
        split, _ = run_sage(args, checkpoint_batches(tokens), split_name,
                            trace_env(args, split_name, index))
        expected = baseline["tokens"]
        if (len(unsplit) != N_PREDICT or len(expected) != N_PREDICT or
                unsplit[:index] != expected[:index] or unsplit[index] == expected[index] or
                split != expected):
            raise RuntimeError(f"{case}: checkpoint difference did not reproduce or batch matching failed")

        def logits(name):
            return array("f", (args.raw / f"{name}.f32").read_bytes())

        ids = [unsplit[index], expected[index]]
        server_logits = logits(server_name)
        print(json.dumps({
            "case": case, "first_difference": index, "ids": ids,
            "batches": [len(batch) for batch in checkpoint_batches(tokens)],
            "server_prompt_calls": baseline["timings"]["steps"]["prompt_decode_n"],
            "unsplit": logit_distance(logits(unsplit_name), server_logits, ids),
            "matched_split": logit_distance(logits(split_name), server_logits, ids),
        }), flush=True)


def proc_kib(path, key):
    for line in Path(path).read_text().splitlines():
        if line.startswith(f"{key}:"):
            return int(line.split()[1])
    raise RuntimeError(f"{key} is missing from {path}")


def benchmark_server(args, tokens, name):
    with server(args, name) as (port, pid, ready_ms):
        payload = completion_input(tokens, stream=True, timings_per_token=True)
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=120)) as conn:
            start = time.perf_counter()
            conn.request("POST", "/completion", json.dumps(payload), {"Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError(f"completion failed: {response.status} {response.read()!r}")
            first = None
            final = None
            tokens_out = []
            with (args.raw / f"{name}.sse").open("wb") as stream:
                for line in response:
                    received = time.perf_counter()
                    stream.write(line)
                    if not line.startswith(b"data:"):
                        continue
                    data = line[5:].strip()
                    if data == b"[DONE]":
                        break
                    event = json.loads(data)
                    if "error" in event:
                        raise RuntimeError(f"completion error: {event['error']}")
                    if event["stop"]:
                        final = event
                    elif event["tokens"]:
                        tokens_out.extend(event["tokens"])
                        if first is None:
                            first = (1000 * (received - start), event["timings"]["predicted_ms"])
        if (first is None or final is None or len(tokens_out) != N_PREDICT or final["truncated"]):
            raise RuntimeError("incomplete streaming response")
        metrics = final["timings"]
        if metrics["prompt_n"] != len(tokens) or metrics["cache_n"] != 0:
            raise RuntimeError("server did not prefill the entire prompt")
        steps = metrics["steps"]
        if steps["gen_decode_n"] != N_PREDICT - 1:
            raise RuntimeError("server did not run the expected number of serial decode steps")
        ttft_wall, first_sample_ms = first
        decode_ms = metrics["predicted_ms"] - first_sample_ms
        summary = {
            "load_ms": ready_ms,
            "prefill_ms": metrics["prompt_ms"],
            "prefill_tokens_per_second": metrics["prompt_per_second"],
            "ttft_ms": metrics["prompt_ms"] + first_sample_ms,
            "http_ttft_ms": ttft_wall,
            "decode_ms": decode_ms,
            "tokens_per_second": 1000 * (N_PREDICT - 1) / decode_ms,
            "server_native_decode_tps": 1000 * steps["gen_decode_n"] / steps["gen_decode_ms"],
            "server_sample_ms": steps["sample_ms"],
            "peak_rss_kib": proc_kib(f"/proc/{pid}/status", "VmHWM"),
            "prompt_tokens": len(tokens),
            "generated_tokens": len(tokens_out),
        }
        save(args.raw / f"{name}-metrics.json", summary)
        return tokens_out, summary


def run_cost(args):
    fixtures = json.loads(FIXTURES.read_text())
    fixture = next(item for item in fixtures if item["case"] == "nl-12333")
    tokens = fixture["tokens"]
    expected = None
    engines = {"sage": run_sage, "server": benchmark_server}
    for trial in range(1, 5):
        order = ("sage", "server") if trial % 2 else ("server", "sage")
        for engine in order:
            # Leave room for the measured process above the 4 GiB host reserve.
            if proc_kib("/proc/meminfo", "MemAvailable") < 5 * 1024 * 1024:
                raise RuntimeError("insufficient host memory for an isolated cost run")
            generated, metrics = engines[engine](args, tokens, f"{trial}-{engine}")
            if expected is None:
                expected = generated
            if len(generated) != N_PREDICT or generated != expected:
                raise RuntimeError(f"{trial}-{engine}: incomplete or divergent output")
            print(json.dumps({"trial": trial, "case": fixture["case"], "engine": engine, **metrics}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["parity", "cost", "diagnose"])
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--sage", type=Path, required=True)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--threads", type=int, choices=range(1, 5), default=4)
    parser.add_argument("--flash", choices=["auto", "off", "on"], default="auto")
    parser.add_argument("--checkpoints", type=int, default=0)
    parser.add_argument("--write-fixtures", action="store_true")
    parser.add_argument("--match-checkpoint-split", action="store_true")
    parser.add_argument("--differences", type=Path)
    parser.add_argument("--tracer", type=Path)
    args = parser.parse_args()
    # Server has two HTTP workers in addition to the inference thread setting.
    if os.getpriority(os.PRIO_PROCESS, 0) != 19:
        parser.error("run under nice -n 19")
    if args.mode == "diagnose":
        if args.differences is None or args.tracer is None or args.checkpoints <= 0:
            parser.error("diagnose requires --differences, --tracer and nonzero --checkpoints")
        args.tracer = args.tracer.resolve(strict=True)
    if args.match_checkpoint_split and (args.mode != "parity" or args.checkpoints <= 0):
        parser.error("--match-checkpoint-split requires parity mode and nonzero --checkpoints")
    if args.mode == "cost" and args.checkpoints != 0:
        parser.error("cost mode uses the ordinary prefill schedule on both engines")
    args.server = args.server.resolve(strict=True)
    args.sage = args.sage.resolve(strict=True)
    args.model = args.model.resolve(strict=True)
    args.raw.mkdir(parents=True, exist_ok=False)
    binaries = {}
    for name in ("server", "sage"):
        binary = getattr(args, name)
        with binary.open("rb") as stream:
            binaries[name] = {"path": str(binary), "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
    save(args.raw / "binaries.json", binaries)
    save(args.raw / "environment.json", {
        "cpu_affinity": sorted(os.sched_getaffinity(0)),
        "load_average": os.getloadavg(),
        "threads": args.threads,
        "batch": BATCH,
        "ubatch": UBATCH,
        "context": CONTEXT,
        "flash": args.flash,
        "checkpoints": args.checkpoints,
    })
    {"parity": run_parity, "cost": run_cost, "diagnose": diagnose}[args.mode](args)


if __name__ == "__main__":
    main()
