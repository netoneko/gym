#!/usr/bin/env python3
"""analyse.py REPLAY.jsonl [RUN [not]]: how runs end, what the automaton's states say about being solved, and what stopping by state would give."""
import collections, json, statistics, sys
R = [json.loads(l) for l in open(sys.argv[1])]
if len(sys.argv) > 2: R = [r for r in R if r["run"].startswith(sys.argv[2]) == (len(sys.argv) < 4)]   # RUN: only those runs; RUN not: all others
R = [r for r in R if not r["task"].startswith("skip")]     # nothing to do there: no lifecycle
for model in ("lfm3", "ministral"):
    M = [r for r in R if r["model"] == model]
    if not M: continue
    kinds = collections.Counter(); total = after = 0; lost = []; early = collections.Counter()
    for r in M:
        s = r["steps"]; j = next((i for i, x in enumerate(s) if x["solved"]), None); total += sum(x["cost"] for x in s)
        if j is None: kinds["never solved"] += 1; early[s[-2]["state"] if s[-1]["event"] == "say" and len(s) > 1 else "no closing reply"] += 1
        else:
            kinds["solved, kept" if s[-1]["solved"] else "solved, then lost"] += 1; after += sum(x["cost"] for x in s[j + 1:] if x["event"] != "say")
            if not s[-1]["solved"]: lost.append(r["task"])
    say = statistics.median(r["steps"][-1]["cost"] for r in M if r["steps"][-1]["event"] == "say")
    print(f"\n## {model}: {len(M)} runs of action tasks, {total/len(M):.1f} s of model time a run, closing reply {say:.1f} s (median)\n", dict(kinds), f"\n commands after the task was first solved: {100*after/total:.0f} % of the time; lost on: {dict(collections.Counter(lost))}\n never solved, state when it stopped: {dict(early)}")
    C = collections.defaultdict(lambda: [0, 0, set()])
    for r in M:
        for x in r["steps"]:
            if x["event"] != "say": c = C[x["state"]]; c[0] += x["solved"]; c[1] += 1; c[2].add(r["task"])
    print(" solved in state:", ", ".join(f"{k} {100*a/n:.0f} % ({n} in {len(t)} tasks)" for k, (a, n, t) in C.items()))
    def policy(name, stop):
        good = t = 0; per = collections.defaultdict(list)
        for r in M:
            s = r["steps"]; j = next((i for i, x in enumerate(s) if x["event"] != "say" and stop(s, i)), None)
            ok = s[-1]["solved"] if j is None else s[j]["solved"]; c = sum(x["cost"] for x in s) if j is None else sum(x["cost"] for x in s[:j + 1]) + say
            good += ok; t += c; per[r["task"]].append((ok, c))
        print(f"  {name:62s} {good:3d}/{len(M)} solved  {t/len(M):5.1f} s a run  {3600*good/t:5.0f} an hour")
    st = lambda *names: (lambda s, i: s[i]["state"] in names)
    policy("as recorded", lambda s, i: False)
    policy("stop when solved (needs the grader: the limit)", lambda s, i: s[i]["solved"])
    policy("stop at the first specific output (answered)", st("answered"))
    policy("stop at answered or changed", st("answered", "changed"))
    policy("stop at answered or checked", st("answered", "checked"))
    policy("stop at again, keep the output before it", lambda s, i: i + 1 < len(s) and s[i + 1]["state"] == "again")
    policy("stop at checked", st("checked"))
    policy("stop when stuck", st("stuck"))
    policy("stop when a command repeats with the same result", lambda s, i: s[i]["event"] == "repeat")
