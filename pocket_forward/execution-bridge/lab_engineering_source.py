"""Static inspection of supplied source snippets. Never import or evaluate user code."""
import ast
import io
import re
import tokenize
from collections import Counter

from lab_core import require, tool


_FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)
_SCOPES = (*_FUNCS, ast.ClassDef)


def _tokens(code):
    require(len(code.encode()) <= 8192 and "\0" not in code, "Use up to 8 KiB of Python text")
    tokens = []
    depth = 0
    try:
        for token in tokenize.generate_tokens(io.StringIO(code).readline):
            if token.type == tokenize.OP:
                depth += int(token.string in "([{")-int(token.string in ")]}")
            require(0 <= depth <= 48 and len(tokens) < 1600, "Token or nesting limit exceeded")
            tokens.append(token)
    except (tokenize.TokenError, SyntaxError, RecursionError):
        require(False, "Malformed Python tokens")
    return tokens


def _tree(code):
    _tokens(code)
    try:
        tree = ast.parse(code, mode="exec")
    except (SyntaxError, RecursionError, ValueError, OverflowError):
        require(False, "Unable to parse Python snippet")
    todo, n = [(tree, 0)], 0
    while todo:
        node, depth = todo.pop()
        n += 1
        require(depth <= 48 and n <= 1800, "Syntax tree size limit exceeded")
        todo.extend((child, depth+1) for child in ast.iter_child_nodes(node))
    return tree


def _walk(node, scope="<module>"):
    yield scope, node
    if isinstance(node, _SCOPES):
        scope = _qualified(scope, node)
    for child in ast.iter_child_nodes(node):
        yield from _walk(child, scope)


def _qualified(scope, node):
    return (scope+"." if scope != "<module>" else "")+node.name


def _select(tree, kinds):
    return [(s, n) for s, n in _walk(tree) if isinstance(n, kinds)]


def _local(node):
    """Descend without entering nested functions, lambdas or classes."""
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, (*_SCOPES, ast.Lambda)):
            yield child
            yield from _local(child)


def _dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return _dotted(node.value)+"."+node.attr
    if isinstance(node, ast.Call):
        return _dotted(node.func)+"()"
    return "<expression>"


def _imports(tree):
    rows = []
    for scope, node in _select(tree, (ast.Import, ast.ImportFrom)):
        for a in node.names:
            if isinstance(node, ast.Import):
                module, symbol, bound = a.name, None, a.asname or a.name.split(".")[0]
            else:
                module, symbol, bound = "."*node.level+(node.module or ""), a.name, a.asname or a.name
            rows.append([scope, node.lineno, module, symbol, bound])
    return rows


@tool("source.python_imports", "Inventory Python imports and from-imports with aliases, relative levels and lexical scopes",
      {"code": "from .utils import fmt as show\nimport os.path"},
      {"imports": [["<module>", 1, ".utils", "fmt", "show"], ["<module>", 2, "os.path", None, "os"]]})
def python_imports(code: str) -> dict:
    return {"columns": ["scope", "line", "module", "symbol", "binding"], "imports": _imports(_tree(code))}


@tool("source.unused_imports", "Flag Python import bindings never loaded anywhere in the snippet, excluding star and future imports",
      {"code": "import math, decimal\nx = math.pi"}, {"candidates": [[1, "decimal"]]})
def unused_imports(code: str) -> dict:
    tree = _tree(code)
    loads = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    return {"candidates": [[line, name] for _, line, module, _, name in _imports(tree)
                           if module != "__future__" and name != "*" and name not in loads]}


@tool("source.python_signatures", "Describe Python function signatures, positional-only, keyword-only and required parameters",
      {"code": "def f(x, /, b=2, *, c): return x"},
      {"functions": [{"name": "f", "line": 1, "async": False, "positionalOnly": ["x"], "positional": ["b"],
                      "keywordOnly": ["c"], "required": ["x", "c"], "varargs": None, "kwargs": None}]})
def python_signatures(code: str) -> dict:
    result = []
    for scope, n in _select(_tree(code), _FUNCS):
        a = n.args
        pos = a.posonlyargs+a.args
        result.append({"name": _qualified(scope, n), "line": n.lineno, "async": isinstance(n, ast.AsyncFunctionDef),
                       "positionalOnly": [x.arg for x in a.posonlyargs], "positional": [x.arg for x in a.args],
                       "keywordOnly": [x.arg for x in a.kwonlyargs],
                       "required": [x.arg for x in pos[:len(pos)-len(a.defaults)]]+
                                   [x.arg for x, v in zip(a.kwonlyargs, a.kw_defaults) if v is None],
                       "varargs": a.vararg.arg if a.vararg else None, "kwargs": a.kwarg.arg if a.kwarg else None})
    return {"functions": result}


@tool("source.docstrings", "Measure Python class and function docstring coverage with first-line summaries",
      {"code": "def a():\n    'Greet.'\n    pass\ndef b(): pass"},
      {"missing": ["b"], "summaries": [["a", "Greet."]], "coverage": .5})
def docstrings(code: str) -> dict:
    missing, summaries = [], []
    for scope, node in _select(_tree(code), _SCOPES):
        doc = ast.get_docstring(node, clean=False)
        if doc and doc.strip():
            summaries.append([_qualified(scope, node), doc.strip().splitlines()[0]])
        else:
            missing.append(_qualified(scope, node))
    total = len(summaries)+len(missing)
    return {"summaries": summaries, "missing": missing, "coverage": len(summaries)/total if total else None}


@tool("source.python_calls", "Extract Python call sites and lexical enclosing definitions with unresolved dotted callee labels",
      {"code": "def total(xs):\n    return sum(xs)"}, {"calls": [["total", 2, "sum", 1]]})
def python_calls(code: str) -> dict:
    calls = [[s, n.lineno, _dotted(n.func), len(n.args)+len(n.keywords)] for s, n in _select(_tree(code), ast.Call)]
    return {"columns": ["scope", "line", "callee", "argumentExpressions"], "calls": calls}


@tool("source.complexity", "Estimate Python cyclomatic complexity per function counting branches, handlers, boolean choices, comprehensions and cases",
      {"code": "def f(a,b):\n    if a and b: return a\n    return 0"}, {"scores": [["f", 3]]})
def complexity(code: str) -> dict:
    scores = []
    branch = (ast.For, ast.AsyncFor, ast.While, ast.If, ast.IfExp, ast.ExceptHandler)
    for scope, fn in _select(_tree(code), _FUNCS):
        cost = 1
        for stmt in fn.body:
            if isinstance(stmt, _SCOPES):
                continue
            for node in [stmt, *_local(stmt)]:
                if isinstance(node, branch):
                    cost += 1
                elif isinstance(node, ast.BoolOp):
                    cost += len(node.values)-1
                elif isinstance(node, ast.comprehension):
                    cost += 1+len(node.ifs)
                elif isinstance(node, ast.Match):
                    cost += max(0, len(node.cases)-1)+sum(c.guard is not None for c in node.cases)
        scores.append([_qualified(scope, fn), cost])
    return {"scores": scores}


@tool("source.unreachable", "Find Python sibling statements following unconditional return, break, continue or raise",
      {"code": "def f():\n    return 1\n    x = 2"}, {"lines": [3]})
def unreachable(code: str) -> dict:
    dead = []
    for node in ast.walk(_tree(code)):
        for _, children in ast.iter_fields(node):
            terminated = False
            if isinstance(children, list):
                for child in children:
                    if terminated and isinstance(child, ast.stmt):
                        dead.append(child.lineno)
                    if isinstance(child, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                        terminated = True
    return {"lines": sorted(dead)}


@tool("source.mutable_defaults", "Find shared Python function defaults created by mutable literals, comprehensions and built-in collection call names",
      {"code": "def add(x, memo=[], *, seen=set()): pass"}, {"defaults": [["add", "memo", 1], ["add", "seen", 1]]})
def mutable_defaults(code: str) -> dict:
    hits = []
    for scope, fn in _select(_tree(code), _FUNCS):
        a = fn.args
        pos = a.posonlyargs+a.args
        args = pos[len(pos)-len(a.defaults):]+a.kwonlyargs
        for x, v in zip(args, a.defaults+a.kw_defaults):
            if isinstance(v, (ast.List, ast.Set, ast.Dict, ast.ListComp, ast.SetComp, ast.DictComp)) or (
                    isinstance(v, ast.Call) and _dotted(v.func) in ("list", "dict", "set", "bytearray")):
                hits.append([_qualified(scope, fn), x.arg, v.lineno])
    return {"defaults": hits}


@tool("source.literal_keys", "Detect repeated constant keys within Python dictionary literals using Python equality",
      {"code": "d = {1: 'a', True: 'b', '1': 'c'}"}, {"duplicates": [[1, 0, 1]]})
def literal_keys(code: str) -> dict:
    duplicates = []
    for _, mapping in _select(_tree(code), ast.Dict):
        seen = {}
        for i, key in enumerate(mapping.keys):
            if isinstance(key, ast.Constant):
                if key.value in seen:
                    duplicates.append([mapping.lineno, seen[key.value], i])
                else:
                    seen[key.value] = i
    return {"columns": ["line", "firstIndex", "repeatedIndex"], "duplicates": duplicates}


@tool("source.class_map", "Map Python classes to base names and methods declared directly in each class",
      {"code": "class A(B):\n    def run(self): pass"}, {"classes": [["A", ["B"], ["run"]]]})
def class_map(code: str) -> dict:
    return {"classes": [[_qualified(s, n), [_dotted(x) for x in n.bases],
                         [x.name for x in n.body if isinstance(x, _FUNCS)]]
                        for s, n in _select(_tree(code), ast.ClassDef)]}


@tool("source.exception_handlers", "Review Python exception catch clauses for bare catches and empty pass-only handlers",
      {"code": "try: f()\nexcept ValueError: pass\nexcept: raise"},
      {"bare": [3], "passOnly": [2]})
def exception_handlers(code: str) -> dict:
    hits = _select(_tree(code), ast.ExceptHandler)
    return {"bare": [n.lineno for _, n in hits if n.type is None],
            "passOnly": [n.lineno for _, n in hits if all(isinstance(x, ast.Pass) for x in n.body)],
            "handlers": [[s, n.lineno, [_dotted(e) for e in n.type.elts] if isinstance(n.type, ast.Tuple)
                          else [_dotted(n.type)] if n.type else []] for s, n in hits]}


@tool("source.async_points", "Locate await, async for and async with suspension sites, flagging async functions without explicit suspension",
      {"code": "async def read(): return await fetch()\nasync def noop(): pass"},
      {"points": [["read", 1, "Await"]], "withoutSuspension": ["noop"]})
def async_points(code: str) -> dict:
    points, absent = [], []
    for s, fn in _select(_tree(code), ast.AsyncFunctionDef):
        name = _qualified(s, fn)
        sites = [n for n in _local(fn) if isinstance(n, (ast.Await, ast.AsyncFor, ast.AsyncWith))]
        points.extend([name, n.lineno, type(n).__name__] for n in sites)
        if not sites:
            absent.append(name)
    return {"points": points, "withoutSuspension": absent}


@tool("source.annotation_gaps", "Report missing Python type annotations, omitting leading self and cls parameters",
      {"code": "def f(x: int, y): pass"}, {"gaps": [["f", ["y"], True]]})
def annotation_gaps(code: str) -> dict:
    gaps = []
    for s, fn in _select(_tree(code), _FUNCS):
        a = fn.args
        pos = a.posonlyargs+a.args
        if pos and pos[0].arg in ("self", "cls"):
            pos = pos[1:]
        missing = [x.arg for x in pos+[a.vararg]+a.kwonlyargs+[a.kwarg] if x and not x.annotation]
        if missing or not fn.returns:
            gaps.append([_qualified(s, fn), missing, not fn.returns])
    return {"columns": ["function", "parameters", "missingReturn"], "gaps": gaps}


@tool("source.loop_depth", "Identify nested explicit Python loops with depth reset at definition boundaries",
      {"code": "for a in x:\n    while y: break"}, {"loops": [[1, 1], [2, 2]], "maxDepth": 2})
def loop_depth(code: str) -> dict:
    loops = []

    def visit(node, depth):
        if isinstance(node, _SCOPES):
            depth = 0
        if isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            depth += 1
            loops.append([node.lineno, depth])
        for child in ast.iter_child_nodes(node):
            visit(child, depth)
    visit(_tree(code), 0)
    return {"loops": loops, "maxDepth": max((n for _, n in loops), default=0)}


@tool("source.python_todos", "Extract TODO, FIXME and HACK markers from Python comments while ignoring strings",
      {"code": "x = '# TODO ignore'\n# FIXME: off by one"}, {"items": [[2, "FIXME", "off by one"]]})
def python_todos(code: str) -> dict:
    items = []
    for t in _tokens(code):
        if t.type == tokenize.COMMENT:
            m = re.search(r"\b(TODO|FIXME|HACK)\b[: ]*(.*)", t.string, re.I)
            if m:
                items.append([t.start[0], m[1].upper(), m[2].strip()])
    require(len(items) <= 512, "Over 512 annotations")
    return {"items": items}


@tool("source.structure_compare", "Compare Python abstract syntax trees independent of comments and source formatting",
      {"before": "x=0x10", "after": "x = 16 # hex"}, {"sameTree": True})
def structure_compare(before: str, after: str) -> dict:
    a, b = _tree(before), _tree(after)
    return {"sameTree": ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False),
            "sameText": before == after}


@tool("source.test_inventory", "Discover Python test_ definitions, assert counts and pytest-style marker names lexically",
      {"code": "@pytest.mark.slow\ndef test_add(): assert 1 + 1 == 2"},
      {"tests": [["test_add", 2, 1, ["slow"]]]})
def test_inventory(code: str) -> dict:
    found = []
    for s, fn in _select(_tree(code), _FUNCS):
        if fn.name.startswith("test_"):
            decorators = [_dotted(d.func if isinstance(d, ast.Call) else d) for d in fn.decorator_list]
            markers = [d[12:] for d in decorators if d.startswith("pytest.mark.")]
            found.append([_qualified(s, fn), fn.lineno, sum(isinstance(n, ast.Assert) for n in _local(fn)), markers])
    return {"tests": found}


@tool("source.conflict_blocks", "Parse Git two-way and diff3 merge conflict markers into labeled alternatives and line ranges",
      {"text": "<<<<<<< ours\na\n=======\nb\n>>>>>>> theirs"},
      {"conflicts": [{"lines": [1, 5], "labels": ["ours", "theirs"], "left": ["a"], "base": None, "right": ["b"]}]})
def conflict_blocks(text: str) -> dict:
    conflicts, current, side = [], None, ""
    for i, line in enumerate(text.splitlines(), 1):
        match = re.fullmatch(r"(<<<<<<<|=======|\|{7}|>>>>>>>)(?: (.*))?", line)
        if match is None:
            if current is not None:
                current[side].append(line)
                require(len(current[side]) <= 512, "Over 512 lines per alternative")
            continue
        marker, label = match[1], match[2] or ""
        if marker == "<<<<<<<":
            require(current is None, "Nested conflict")
            current = {"lines": [i], "labels": [label], "left": [], "base": None, "right": []}
            side = "left"
        elif marker == "|||||||":
            require(side == "left", "Unexpected base marker")
            current["base"] = []
            side = "base"
        elif marker == "=======":
            require(side in ("left", "base"), "Unexpected separator")
            side = "right"
        else:
            require(side == "right", "Unexpected end marker")
            current["labels"].append(label)
            current["lines"].append(i)
            conflicts.append(current)
            require(len(conflicts) <= 512, "Over 512 conflicts")
            current, side = None, ""
    require(current is None, "Unterminated conflict")
    return {"conflicts": conflicts}


@tool("source.churn", "Measure line churn between revisions and report half-open changed ranges using SequenceMatcher",
      {"before": "a\nb", "after": "a\nx\ny"}, {"added": 2, "removed": 1, "ranges": [["replace", 1, 2, 1, 3]]})
def churn(before: str, after: str) -> dict:
    from difflib import SequenceMatcher
    a, b = before.splitlines(), after.splitlines()
    require(max(len(a), len(b)) <= 512, "Limit each revision to 512 lines")
    changes = [list(row) for row in SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if row[0] != "equal"]
    return {"ranges": changes, "added": sum(j-i for _, _, _, i, j in changes),
            "removed": sum(j-i for _, i, j, _, _ in changes)}


@tool("source.traceback_frames", "Read Python traceback frame paths, line numbers and function names from a supplied log",
      {"text": '  File "a.py", line 27, in run\nValueError: missing'}, {"frames": [["a.py", 27, "run"]]})
def traceback_frames(text: str) -> dict:
    frames = []
    for line in text.splitlines():
        m = re.fullmatch(r'\s*File "([^"]+)", line ([0-9]{1,10})(?:, in (.*))?', line)
        if m:
            frames.append([m[1], int(m[2]), m[3]])
    require(len(frames) <= 512, "Over 512 traceback frames")
    return {"frames": frames, "innermost": frames[-1] if frames else None}


@tool("source.commit_headers", "Classify Conventional Commit subject lines by type, scope, breaking bang and invalid indices",
      {"subjects": ["feat(ui)!: revise colors", "misc"]},
      {"headers": [["feat", "ui", True, "revise colors"]], "invalid": [1]})
def commit_headers(subjects: list[str]) -> dict:
    headers, invalid = [], []
    for i, subject in enumerate(subjects):
        m = re.fullmatch(r"([a-zA-Z][\w-]*)(?:\(([^()\r\n]+)\))?(!)?: (\S[^\r\n]*)", subject)
        if m:
            headers.append([m[1], m[2], bool(m[3]), m[4]])
        else:
            invalid.append(i)
    return {"headers": headers, "invalid": invalid, "types": dict(Counter(h[0] for h in headers))}


@tool("source.include_directives", "Index literal C and C++ include directive lines by quoted local or angle system syntax",
      {"text": '#include <vector>\n# include "x.h"\n#include <vector>'},
      {"local": ["x.h"], "system": ["vector"], "repeatedLines": [3]})
def include_directives(text: str) -> dict:
    local, system, repeats = {}, {}, []
    for i, line in enumerate(text.splitlines(), 1):
        m = re.match(r'^\s*#\s*include\s*(?:<([^>]+)>|"([^"]+)")', line)
        if m:
            bucket = system if m[1] else local
            path = m[1] or m[2]
            if path in bucket:
                repeats.append(i)
            bucket[path] = i
    require(max(len(local), len(system), len(repeats)) <= 512, "Over 512 directives in a group")
    return {"local": list(local), "system": list(system), "repeatedLines": repeats}


@tool("source.code_ownership", "Summarize per-file contribution concentration and author coverage from changed-line counts",
      {"files": ["a", "a", "b"], "authors": ["Lin", "Sam", "Lin"], "lines": [8, 2, 5]},
      {"files": [["a", "Lin", .8, 2], ["b", "Lin", 1, 1]]})
def code_ownership(files: list[str], authors: list[str], lines: list[int]) -> dict:
    require(files and len(files) == len(authors) == len(lines) and min(lines) > 0 and all(files+authors),
            "Supply aligned filenames, authors and positive changed-line counts")
    grouped = {}
    for path, who, n in zip(files, authors, lines):
        grouped.setdefault(path, Counter())[who] += n
    out = []
    for path, weights in grouped.items():
        top = min(weights, key=lambda who: (-weights[who], who))
        out.append([path, top, weights[top]/sum(weights.values()), len(weights)])
    return {"columns": ["file", "lead", "share", "contributors"], "files": out}


@tool("source.extension_stats", "Group a supplied project file inventory by final extension with byte totals and largest member",
      {"paths": ["a.py", "b.py", "doc.md"], "sizes": [10, 3, 5]},
      {"groups": [[".md", 1, 5, "doc.md"], [".py", 2, 13, "a.py"]]})
def extension_stats(paths: list[str], sizes: list[int]) -> dict:
    from pathlib import PurePosixPath
    require(paths and len(paths) == len(sizes) == len(set(paths)) and min(sizes) >= 0,
            "Supply distinct relative filenames with nonnegative byte counts")
    buckets = {}
    for i, name in enumerate(paths):
        require(name and not name.endswith("/"), "Supply file names")
        buckets.setdefault(PurePosixPath(name).suffix.lower(), []).append(i)
    return {"columns": ["extension", "count", "bytes", "largest"],
            "groups": [[ext, len(idx), sum(sizes[i] for i in idx), paths[max(idx, key=lambda i: sizes[i])]]
                       for ext, idx in sorted(buckets.items())]}
