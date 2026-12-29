"""Adds missing standard-library imports to Python source: source on stdin; prints {"added": [...], "source": ...} (docs/archive/tools-syntax.md).
Runs in the interpreter that will run the source, before it runs, so nothing is ever run twice. An import is added only if the name is
bound nowhere in the source and every use fits the one binding listed here; anything else is left for the model to see and fix."""
import ast, builtins, importlib, json, sys

MODULES = {"os", "sys", "re", "json", "math", "subprocess", "shutil", "hashlib", "itertools", "functools", "collections", "csv", "random",
           "string", "tempfile", "textwrap", "pathlib", "stat", "fnmatch", "tarfile", "zipfile", "gzip", "base64", "io", "time", "glob"}
NAMES = {"Path": "pathlib", "defaultdict": "collections", "Counter": "collections", "OrderedDict": "collections"}


def repair(source):
    tree = ast.parse(source, "<tool-call>")
    bound, loads, attrs = set(dir(builtins)) | {"__file__", "__name__", "__doc__"}, {}, {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            bound.add(n.id)
        elif isinstance(n, ast.Name):
            loads[n.id] = loads.get(n.id, 0) + 1
        elif isinstance(n, ast.arg):
            bound.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            if any(a.name == "*" for a in n.names):
                return [], source
            bound.update((a.asname or a.name).split(".")[0] for a in n.names)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            bound.update(n.names)
        elif isinstance(n, (ast.ExceptHandler, getattr(ast, "MatchAs", ()), getattr(ast, "MatchStar", ()))) and n.name:
            bound.add(n.name)
        elif isinstance(n, getattr(ast, "MatchMapping", ())) and n.rest:
            bound.add(n.rest)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            attrs.setdefault(n.value.id, []).append(n.attr)
    added = []
    for name in sorted(set(loads) - bound):
        if name in MODULES:   # only ever used as name.something, and the module has every such thing
            module = importlib.import_module(name)
            if len(attrs.get(name, [])) == loads[name] and all(hasattr(module, a) for a in attrs[name]):
                added.append(f"import {name}")
        elif name in NAMES and hasattr(importlib.import_module(NAMES[name]), name):
            added.append(f"from {NAMES[name]} import {name}")
    if not added:
        return [], source
    after, first = 0, None   # behind a docstring and future imports, which must stay first
    for i, n in enumerate(tree.body):
        doc = i == 0 and isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)
        if not doc and not (isinstance(n, ast.ImportFrom) and n.module == "__future__"):
            first = n
            break
        after = n.end_lineno
    if after and first is not None and min([first.lineno] + [d.lineno for d in getattr(first, "decorator_list", [])]) <= after:
        return [], source   # on one line with ;
    lines = source.split("\n")
    fixed = "\n".join(lines[:after] + added + lines[after:])
    new = ast.parse(fixed, "<tool-call>")
    rest = [ast.dump(n) for n in new.body]
    k = next((i for i, n in enumerate(tree.body) if n is first), len(tree.body))
    if rest[:k] + rest[k + len(added):] != [ast.dump(n) for n in tree.body]:
        return [], source   # not the same program plus the imports
    return added, fixed


if __name__ == "__main__":
    source = sys.stdin.buffer.read().decode()
    try:
        added, fixed = repair(source)
    except (SyntaxError, ValueError, ImportError, RecursionError):
        added, fixed = [], source
    print(json.dumps({"added": added, "source": fixed}))
