"""Frozen, data-only replay plans for the six short, synthetic discovery cases."""
from dataclasses import dataclass, asdict
from pathlib import Path
import json
import random

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE.parent / "debug-discovery/cases.json").read_text())
# Explicitly reviewed short fixture IDs; never include long/security tasks.
CLAUSES = {
    "nl-783": ("keeping relative path names", 'Copy "src/prog.js" and "images/icon.jpg"'),
    "nl-646": ("keep file extensions the same", "every file in the current directory tree"),
    "nl-7721": ("under current directory", "to *nemcompany* files/directories"),
    "nl-12252": ("end with 5 digits", 'directories in the folder "test"'),
    "nl-2088": ("under asia and emea directory", "*.gz files/directories"),
}
NAMES = tuple(f"case-{n}" for n in range(1, 7))
TEMPS = (0.2, 0.7, 1.2)
SEEDS = (101, 102, 103)
ARMS = ("R0", "R1", "R2", "R3", "R4")
# R5 is a terminal gate, not a generation arm.
ORIGINAL_RIGHT = frozenset(("case-3", "case-5"))

@dataclass(frozen=True)
class Trial:
    case: str
    arm: str
    mode: str
    turn: int
    text: str
    seed: int
    temperature: float
    top_p: float = 0.8

    @property
    def key(self):
        return f"{self.case}-{self.arm}-s{self.seed}-t{self.temperature:g}"

def trial(name, arm, seed, temp):
    if name not in NAMES or arm not in ARMS or temp not in TEMPS or seed not in SEEDS:
        raise ValueError("outside frozen replay grid")
    info = CASES[name]
    if info["kind"] != "short":
        raise ValueError("only local synthetic fixtures")
    a, b = CLAUSES[info["task"]]
    mode, turn, text = {
        "R0": ("back", info["turns"], ""),
        "R1": ("back", 1, ""),
        "R2": ("back", 1, f"Pay particular attention to this requirement from the original request: {a}."),
        "R3": ("back", 1, f"Both of these requirements from the original request must hold: {a}; {b}."),
        "R4": ("new_conversation", 0, ""),
    }[arm]
    return Trial(name, arm, mode, turn, text, seed, temp)

def grid(stage):
    # Screening: all policies at ordinary sampling. Follow-up: same fixed factorial
    # at cold/hot temperatures; don't select winners on the screening data.
    temps = {"screen": (0.7,), "temperature": (0.2, 1.2)}[stage]
    rows = [trial(n, arm, seed, t) for n in NAMES for seed in SEEDS for t in temps for arm in ARMS]
    random.Random(20270102).shuffle(rows)
    return sorted(rows, key=lambda r: CASES[r.case]["model"])

def terminal_gate(verdict):
    """Tri-state independent verifier: no positive evidence means abstain."""
    if verdict is True:
        return "stop"
    if verdict is False:
        return "continue"
    return "abstain"

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=("screen", "temperature"))
    for row in grid(p.parse_args().stage):
        print(json.dumps(dict(key=row.key, **asdict(row))))
