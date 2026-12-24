"""Closed fixture replay. Only exact commands can advance the simulated state."""
from agent import run, sequence

cases = [
    ("Pull busybox then run /bin/busybox echo hi in a disposable busybox container.",
     [("box pull busybox", "Pulled busybox"), ("box run --rm busybox /bin/busybox echo hi", "hi")]),
    ("Use cat to read target.txt, then use cat to print the file it names.",
     [("cat target.txt", "version.rs"), ("cat version.rs", "const VERSION: u8 = 1;")]),
    ("Create hello.sh containing echo hello using echo, then run it with sh.",
     [("echo 'echo hello' > hello.sh", ""), ("sh hello.sh", "hello")]),
]


def replay(task, script):
    pending = list(script)

    def fixture(command):
        print(" ", repr(command))
        if not pending or command != pending[0][0]:
            raise ValueError("unexpected command")
        return 0, pending.pop(0)[1]

    try:
        if isinstance(task, list):
            sequence(task, fixture)
        else:
            run(task, fixture, hints=None)
        return not pending
    except (ValueError, RuntimeError):
        return False


if __name__ == "__main__":
    for task, script in cases:
        print(task)
        print("PASS" if replay(task, script) else "FAIL")

steps = [
    ["Pull busybox from Docker Hub.", "Run /bin/busybox echo hi in a disposable busybox container."],
    ["Print target.txt using cat.", "Use cat to print the file named by the previous output."],
    ["Write the literal line 'echo hello' to hello.sh using echo.", "Run hello.sh with sh."],
]

if __name__ == "__main__":
    for plan, (_, script) in zip(steps, cases):
        print(plan)
        print("PASS" if replay(plan, script) else "FAIL")
