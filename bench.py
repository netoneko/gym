"""First command exact match. Never execute generated commands."""
import json
import sys
import time
from agent import start, step, routed

DEV = [
    ("List active boxes.", "box ps"),
    ("Pull busybox from Docker Hub.", "box pull busybox"),
    ("Stop the box named test1.", "box close test1"),
    ("Run /bin/busybox uname in a new disposable busybox container.", "box run --rm busybox /bin/busybox uname"),
    ("Print the current directory.", "pwd"),
    ("Print the contents of main.rs.", "cat main.rs"),
    ("Find lines containing TODO in lib.rs using grep.", "grep TODO lib.rs"),
    ("Check syntax of build.sh with sh without executing it.", "sh -n build.sh"),
]
TEST = [
    ("Show locally stored container images.", "box images"),
    ("Show details of box demo.", "box show demo"),
    ("Execute id inside the running box named web.", "box use web id"),
    ("Build an image tagged tiny:1 from the current directory.", "box build -t tiny:1 ."),
    ("Run the Rust test suite with cargo.", "cargo test"),
    ("Create directory tree src/bin including parents.", "mkdir -p src/bin"),
    ("Print the last 5 lines of app.log.", "tail -n 5 app.log"),
    ("Rename old.rs to new.rs.", "mv old.rs new.rs"),
]


def bench(label, split, mode):
    tasks = {"dev": DEV, "test": TEST}[split]
    hints = {"route":"", "plain":"", "docs":open("examples.txt").read()}[mode]
    hits = 0
    for task, expected in tasks:
        t = time.monotonic()
        try:
            command, usage, timings = step(routed(task) if mode == "route" else start(task, hints))
        except ValueError as error:
            command, usage, timings = str(error), None, None
        hit = command.strip() == expected
        hits += hit
        print(json.dumps(dict(label=label, split=split, mode=mode, task=task, expected=expected,
                              command=command, hit=hit, seconds=time.monotonic()-t,
                              usage=usage, timings=timings)), flush=True)
    print(label, split, mode, hits, "/", len(tasks), file=sys.stderr)


if __name__ == "__main__":
    bench(*sys.argv[1:])
