"""Provisional automatic grades; not manual correctness and not policy feedback."""
from collections import defaultdict
import argparse
import json
from pathlib import Path
from plan import CASES, ORIGINAL_RIGHT

def score(paths):
    rows = {}
    for root in paths:
        for p in root.glob("*/complete.json"):
            d = p.parent
            a = json.loads((d / "plan.json").read_text())
            g = json.loads((d / "graded.jsonl").read_text().splitlines()[-1])
            k = (a["case"], a["seed"], a["temperature"], a["arm"])
            if k in rows:
                raise ValueError(f"duplicate trial: {k}")
            rows[k] = g
    groups = defaultdict(list)
    for (case, seed, temp, arm), g in rows.items():
        key = (CASES[case]["model"], temp, arm)
        groups[key].append((case, seed, g))
    for (model, temp, arm), group in sorted(groups.items()):
        bad = [(c, s, g) for c, s, g in group if c not in ORIGINAL_RIGHT]
        controls = [g for c, _, g in group if c in ORIGINAL_RIGHT]
        paired = [(g, rows[(c,s,temp,"R0")]) for c,s,g in bad if (c,s,temp,"R0") in rows]
        print(model, temp, arm,
              "failed cases/output replays", sum(g["grade"] is True for _,_,g in bad), "/", len(bad),
              "answer", sum(g["answer_grade"] is True for _,_,g in bad),
              "controls output", sum(g["grade"] is True for g in controls), "/", len(controls),
              "paired gain/loss vs R0", sum(a["grade"] and not b["grade"] for a,b in paired),
              sum(b["grade"] and not a["grade"] for a,b in paired), "n", len(paired))
    print("Automatic grades only; check missing/partial trials and blind-read results before drawing conclusions.")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("paths", nargs="+", type=Path)
    score(p.parse_args().paths)
