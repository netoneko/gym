"""Replay committed observations as data, never run archived shell commands."""
import json
import tarfile
from plan import HERE, CASES, NAMES, ORIGINAL_RIGHT, terminal_gate

def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

def main():
    root = HERE.parent.parent
    with tarfile.open(root / "evidence/rules/receipts.tar.xz") as archive:
        print("R5: old automatic output grade on original runs (manual labels as reference)")
        for name in NAMES:
            p = CASES[name]["run"].removeprefix("rules/") + "/row.json"
            r = json.load(archive.extractfile(p))
            print(name, CASES[name]["model"], "correct" if name in ORIGINAL_RIGHT else "failed",
                  "gate", terminal_gate(r.get("passed")))
    print("Historical same-hint, same-seed checkpoint comparisons (not new trials):")
    for who in ("sol", "glm"):
        for name in NAMES:
            d = root / "evidence/debug-discovery" / who / name
            rows = read_rows(d / "tries.jsonl")
            grades = {r["n"]: r["grade"] for r in read_rows(d / "graded.jsonl")}
            for i, a in enumerate(rows):
                for b in rows[i+1:]:
                    if a["text"] == b["text"] and a["seed"] == b["seed"] and (a["mode"], a["turn"]) != (b["mode"], b["turn"]):
                        print(who, name, "seed", a["seed"], a["mode"], a["turn"], grades.get(a["n"]), "->", b["mode"], b["turn"], grades.get(b["n"]))

if __name__ == "__main__":
    main()
