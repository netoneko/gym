"""Fixed-grid fixture experiment; no supervisor, no policy selector, no external targets."""
import argparse
import fcntl
import json
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path
from plan import HERE, CASES, grid

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("screen", "temperature"))
    p.add_argument("out", type=Path)
    p.add_argument("--model", choices=("bonsai", "lfm3"), required=True)
    p.add_argument("--limit", type=int, default=None, help="maximum new trials; resume in the same directory")
    args = p.parse_args()
    if args.limit is not None and args.limit < 1:
        p.error("--limit must be positive")
    need = ("TB2", "NL", "ROOT", "GPU_LOCK", "SOCRATES_" + args.model.upper())
    missing = [k for k in need if not os.environ.get(k)]
    if missing:
        p.error("missing existing isolated Gym runtime configuration: " + ", ".join(missing))
    sys.path.insert(0, str(HERE.parent / "debug-discovery"))
    import lab

    # This fixed fixture experiment does not need Internet access. The sandbox
    # still uses its existing namespaces; deny even its deliberately exposed relay.
    lab.tb.net.Relay.one = lambda self, client: client.close()
    old_system = lab.tb.system
    lab.tb.system = lambda m: old_system(m).replace("The network is available.", "There is no network.")
    args.out.mkdir(parents=True, exist_ok=True)
    rows = [r for r in grid(args.stage) if CASES[r.case]["model"] == args.model]
    pending = [r for r in rows if not (args.out / r.key / "complete.json").exists()]
    if args.limit is not None:
        pending = pending[:args.limit]
    if not pending:
        return
    base_turn = lab.tb.Joined.turn
    if args.model == "lfm3":
        lab.tb.talk.render = lab.nl_lfm.render
    cls = lab.nl_lfm.Socrates if args.model == "lfm3" else lab.tb.live.Socrates
    with open(os.environ["GPU_LOCK"], "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        model = cls(os.environ["SOCRATES_" + args.model.upper()])
        try:
            model.tokens("ready")
            for r in pending:
                path = args.out / r.key
                if path.exists():
                    raise RuntimeError(f"partial trial exists; preserve it and use a fresh output directory: {path}")
                path.mkdir()
                (path / "plan.json").write_text(json.dumps(asdict(r), indent=2))
                # All continuation sampling uses the assigned fixed temperature;
                # no feedback from grades or one trial into any other trial.
                def turn(self, st, name, seed, *a, **kw):
                    return base_turn(self, st, name, seed, (r.temperature, r.top_p), **kw)
                lab.tb.Joined.turn = turn
                try:
                    bench = lab.Lab(path, r.case)
                    bench.gpu = lambda f: (f(model), 0.0, 0.0)
                    bench.n["try_worker"] = 1
                    bench.try_worker(r.mode, r.turn, r.text, r.seed,
                                     "fixed paired replay", r.arm, "general" if r.text else "none")
                    (path / "complete.json").write_text(json.dumps({"key": r.key, "at": time.time()}))
                    print(r.key, "complete", flush=True)
                finally:
                    lab.tb.Joined.turn = base_turn
        finally:
            model.p.kill()
            model.p.wait()

if __name__ == "__main__":
    main()
