"""An explicit lifecycle automaton over what a tool-using agent visibly does (docs/lifecycle.md). No model, no grader.

event(command, output, status, seen) names what one bash call was; step(state, event) is the transition, computed from the tensor T:
next[k] = sum over i, j of T[k][i][j] * state[i] * event[j], with one-hot state and event."""
import re

STATES = ["start", "looked", "answered", "again", "changed", "checked", "failed", "stuck", "done"]
EVENTS = ["look", "read", "empty", "change", "fail", "repeat", "say"]
RULES = {  # state: next state for each event, in the order of EVENTS
    "start":    "looked   answered looked   changed failed stuck done",   # nothing done yet
    "looked":   "looked   answered looked   changed failed stuck done",   # knows more, has produced nothing
    "answered": "again    again    again    changed failed stuck done",   # a command printed something specific
    "again":    "again    again    again    changed failed stuck done",   # and it went on looking
    "changed":  "checked  checked  checked  changed failed stuck done",   # a command changed files
    "checked":  "checked  checked  checked  changed failed stuck done",   # and it has looked at the result
    "failed":   "looked   answered looked   changed stuck  stuck done",   # the last command failed
    "stuck":    "looked   answered looked   changed stuck  stuck done",   # failed twice, or the same command gave the same result
    "done":     "done     done     done     done    done   done  done",
}
T = [[[int(RULES[s].split()[j] == k) for j in range(len(EVENTS))] for s in STATES] for k in STATES]

LOOK = re.compile(r"\s*(cd \S+\s*(&&|;)\s*)?(pwd|ls|ls -\w+|tree|stat|file|cat|head|whoami|which|type|uname)\b[^|;&><]*$")
CHANGE = re.compile(r"(^|[;&|(]|\bthen\b|\bdo\b|\bxargs( -\S+( \{\})?)*|-exec(dir)?|-ok|\bsudo)\s*(rm|rmdir|mv|cp|mkdir|touch|chmod|chown|ln|tee|rename|install|truncate|dd|gzip|gunzip|unzip|zip|patch)\b"
                    r"|\bsed\b[^|;]*\s-\w*i|\btar\b\s+-?\w*[cx]|-delete\b|\bsort\b[^|;]*\s-o\b")
REDIRECT = re.compile(r"(?<![0-9&=<>-])1?>>?\s*(?!&|/dev/null|/dev/std)[\w./\"'$~{]")


def event(command, output, status, seen):
    """seen: the (command, output) pairs so far; the caller adds this one afterwards."""
    if (command.strip(), output) in seen:
        return "repeat"
    if status not in (0, None) and not (status == 1 and not output):   # grep and test say "no" with a silent 1
        return "fail"
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", "Q", command)                    # a quoted > or rm is text...
    if CHANGE.search(bare) or REDIRECT.search(bare) or " -c" in bare and CHANGE.search(re.sub("['\"]", ";", command)):   # ...unless a shell gets it
        return "change"
    if not output:
        return "empty"
    return "look" if LOOK.match(command) else "read"


def tool_event(kind, call, output, status, seen):
    """The same for a tool that runs no command: kind is look or change. A refused edit has changed nothing, and one that worked is a change even if it was done before."""
    if status not in (0, None):
        return "repeat" if (call.strip(), output) in seen else "fail"
    return "repeat" if kind == "look" and (call.strip(), output) in seen else kind


def plain(output):
    """An output for comparing two models' answers: order of lines, spacing, ./ and /testbed/ do not count."""
    return "\n".join(sorted(re.sub(r"\s+", " ", re.sub(r"(^|\s)(\./|/testbed/?)", r"\1", l)).strip() for l in output.strip().split("\n")))


def step(state, ev):
    s = [int(x == state) for x in STATES]; e = [int(x == ev) for x in EVENTS]
    out = [sum(T[k][i][j]*s[i]*e[j] for i in range(len(s)) for j in range(len(e))) for k in range(len(STATES))]
    assert sum(out) == 1, (state, ev)
    return STATES[out.index(1)]


def test():
    assert all(sum(T[k][i][j] for k in range(len(STATES))) == 1 for i in range(len(STATES)) for j in range(len(EVENTS)))   # total and deterministic
    ev = lambda c, o="x", s=0, seen=(): event(c, o, s, seen)
    for c in ("rm a", "find . -name '*.txt' -exec mv {} b +", "find . -print0 | xargs -0 rm", "sed -i s/a/b/ f", "tar -czf a.tgz b", "sort f > g", "cat a b >> c", "for f in *; do mv \"$f\" x; done",
              "find . -type d -empty -delete", "echo hi > \"$f\"", "find . -exec sh -c 'mv \"$1\" x' _ {} +", "cd /testbed && mkdir q"):
        assert ev(c) == "change", c
    for c in ("find . | wc -l", "grep -r 'rm x' .", "awk '$1 > 3' f", "ls *.jpg | sort", "find . -name 'a>b' 2>/dev/null", "echo -n x | md5sum", "grep x f 2>&1", "wc -l < f"):
        assert ev(c) == "read", c
    for c in ("ls -la /testbed", "pwd", "cat f", "cd d && ls"):
        assert ev(c) == "look", c
    assert ev("grep x f", "", 1) == "empty" and ev("grep x f", "no such file", 2) == "fail" and ev("ls", "a", 0, {("ls", "a")}) == "repeat"
    assert tool_event("look", "r", "x", 0, ()) == "look" and tool_event("look", "r", "x", 0, {("r", "x")}) == "repeat"
    assert tool_event("change", "e", "x", 0, {("e", "x")}) == "change" and tool_event("change", "e", "absent", 1, ()) == "fail" and tool_event("change", "e", "absent", 1, {("e", "absent")}) == "repeat"
    def path(*es):
        s = "start"
        for e in es: s = step(s, e)
        return s
    assert path("read", "say") == "done" and path("change", "look") == "checked" and path("fail", "fail") == "stuck" and path("fail", "read") == "answered" and path("read", "look", "look") == "again"
    assert path("say", "change") == "done" and path("look", "change", "read", "change") == "changed"
    assert plain("./b  x\n/testbed/a\n") == plain("a\nb x") != plain("a\nb y")
    print("ok")


if __name__ == "__main__":
    test()
