"""Static imports and change analysis. Never open or execute a supplied path."""
from collections import deque
import re
from .contracts import Refused, Route, fields

MAP = "dev.import_map"
BOUNDARIES = "dev.module_boundaries"
TESTS = "dev.change_tests"
DESCRIPTIONS = {
    MAP: "Trace supplied JS, TS and Python imports by source line, separating local edges, external names and uncertain imports.",
    BOUNDARIES: "Group coupled source files into strongly connected components and produce parallel dependency-first rebuild batches.",
    TESTS: "Select supplied tests affected by changed source files and explain static import paths and uncovered changes.",
}
PATH_PATTERN = r"^(?:[A-Za-z0-9_@-][A-Za-z0-9_@.-]*/)*[A-Za-z0-9_@-][A-Za-z0-9_@.-]*\.(?:js|jsx|mjs|cjs|ts|tsx|mts|cts|py|pyi|json)$"
PATH = dict(type="string", minLength=1, maxLength=120, pattern=PATH_PATTERN)
SENSITIVE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY|(?:gh[pousr]_|github_pat_|sk-)[a-z0-9_-]{12,}"
    r"|AKIA[A-Z0-9]{16}|https?://[^/\s]+@|\bbearer\s+[^\s]+"
    r"""|\b(?:password|api[_ -]?key|access[_ -]?token|secret|token|credential|authorization|cookie|private[_ -]?key)["']?\s*[:=]\s*\S""",
    re.I,
)
JS_EXT = ("js", "jsx", "mjs", "cjs", "ts", "tsx", "mts", "cts", "json")
SAFE_SPEC = re.compile(r"[A-Za-z0-9@_./-]{1,120}|node:[A-Za-z0-9_./-]{1,115}")
WORD = re.compile(r"[A-Za-z_$0-9]+")
PY_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def array(item, lo=1, hi=48):
    return dict(type="array", minItems=lo, maxItems=hi, items=item)


def obj(**keys):
    return dict(type="object", properties=keys, required=list(keys), additionalProperties=False)


GRAPH = dict(nodes=array(PATH), edges=array(array(PATH, 2, 2), 0, 128))
SCHEMAS = {
    MAP: obj(files=array(obj(path=PATH, text=dict(type="string", maxLength=16000)))),
    BOUNDARIES: obj(**GRAPH),
    TESTS: obj(**GRAPH, changed=array(PATH), tests=array(PATH, 0)),
}


def check(ok, msg="Invalid source graph arguments"):
    if not ok:
        raise Refused(msg)


def check_paths(paths, minimum=1):
    check(type(paths) is list and minimum <= len(paths) <= 48)
    for path in paths:
        check(type(path) is str and len(path) <= 120 and re.fullmatch(PATH_PATTERN, path)
              and not SENSITIVE.search(path) and all(not part.endswith(".") for part in path.split("/")),
              "Use bounded project-relative source paths")
    check(len(set(x.lower() for x in paths)) == len(paths), "Duplicate or case-colliding paths")


def validate(route, a):
    fields(a, SCHEMAS[route]["required"])
    if route == MAP:
        check(type(a["files"]) is list and 1 <= len(a["files"]) <= 48)
        for f in a["files"]:
            fields(f, ["path", "text"])
            text = f["text"]
            check(type(text) is str and len(text) <= 16000
                  and not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff\u202a-\u202e\u2066-\u2069]", text)
                  and not SENSITIVE.search(text), "Use bounded source without credentials or control codes")
        check_paths([f["path"] for f in a["files"]])
    else:
        check_paths(a["nodes"])
        nodes = set(a["nodes"])
        check(type(a["edges"]) is list and len(a["edges"]) <= 128)
        for edge in a["edges"]:
            check(type(edge) is list and len(edge) == 2 and all(type(x) is str and x in nodes for x in edge),
                  "Every edge must reference two supplied files")
        check(len(set(map(tuple, a["edges"]))) == len(a["edges"]), "Duplicate edges")
        if route == TESTS:
            check_paths(a["changed"])
            check_paths(a["tests"], 0)
            check(set(a["changed"] + a["tests"]) <= nodes, "Unknown file in changes or tests")
    return a


def lex(source, py, report):
    """Return (token, start line). Quoted tokens carry a sentinel prefix."""
    s = source.replace("\r\n", "\n").replace("\r", "\n")
    tokens = []
    i, line = 0, 1
    while i < len(s):
        c = s[i]
        start = i
        if c in " \n\t" or (py and s.startswith("\\\n", i)):
            i += 2 if c == "\\" else 1
        elif (py and c == "#") or (not py and (s.startswith("//", i) or (i == 0 and s.startswith("#!")))):
            i = s.find("\n", i)
            if i == -1:
                break
        elif not py and s.startswith("/*", i):
            i = s.find("*/", i + 2)
            if i == -1:
                report(line, "", "unterminated")
                break
            i += 2
        elif c in "'\"" or (not py and c == chr(96)):
            sep = c * 3 if py and s.startswith(c * 3, i) else c
            i += len(sep)
            while i < len(s) and not s.startswith(sep, i):
                if s[i] == "\n" and len(sep) == 1 and c != chr(96):
                    break
                i += 2 if s[i] == "\\" else 1
            if not s.startswith(sep, i):
                report(line, "", "unterminated")
                break
            body = s[start+len(sep):i]
            if c == chr(96) and "$" + "{" in body and re.search(r"\b(?:import|require)\s*\(", body):
                report(line, "", "dynamic")
            tokens.append(("'" + body if c != chr(96) and len(sep) == 1 else "'", line))
            i += len(sep)
        elif (not py and c == "/" and
              (not tokens or tokens[-1][0] in ("=", "!", "(", "[", "{", ",", ":", ";", "?", ">", "return", "throw"))):
            # Mask regular expressions in common expression positions.
            i += 1
            inside = False
            while i < len(s) and s[i] != "\n":
                if s[i] == "\\":
                    i += 2
                    continue
                if s[i] in "[]":
                    inside = s[i] == "["
                if s[i] == "/" and not inside:
                    break
                i += 1
            if i >= len(s) or s[i] != "/":
                report(line, "", "unterminated")
                break
            i += 1
            tokens.append(("'", line))
        else:
            m = WORD.match(s, i)
            i = m.end() if m else i + 1
            tokens.append((s[start:i], line))
        line += s.count("\n", start, i)
    return tokens


def parse_js(tokens, link, report):
    w = [x for x, _ in tokens] + [""] * 5
    for i, (t, line) in enumerate(tokens):
        if t not in ("require", "import", "export") or (i and w[i-1] == "."):
            continue
        if t in ("require", "import") and w[i+1] == "(":
            if w[i+2].startswith("'") and w[i+3] == ")":
                link(line, w[i+2][1:])
            else:
                report(line, "", "dynamic")
        elif t == "import" and w[i+1].startswith("'"):
            link(line, w[i+1][1:])
        elif t in ("import", "export") and w[i+1] != ".":
            if t == "export" and w[i+1] not in ("{", "*", "type"):
                continue
            for j in range(i+1, min(len(tokens), i+257)):
                if w[j] in (";", "import", "export", "="):
                    break
                if w[j] == "from" and w[j+1].startswith("'"):
                    link(line, w[j+1][1:])
                    break
            else:
                if t == "import":
                    report(line, "", "unsupported")


def parse_py(tokens, link, report):
    w = [x for x, _ in tokens] + [""] * 4
    i = 0
    while i < len(tokens):
        t, line = tokens[i]
        i += 1
        if t in ("__import__", "import_module") and w[i] == "(":
            report(line, "", "dynamic")
        if t not in ("import", "from") or (i > 1 and tokens[i-2][1] == line and w[i-2] not in (":", ";")):
            continue
        prefix = ""
        if t == "from":
            j = i
            while w[i] == "." or (w[i] != "import" and PY_NAME.fullmatch(w[i])):
                i += 1
            prefix = "".join(w[j:i])
            if not prefix or w[i] != "import":
                report(line, "", "unsupported")
                continue
            i += 1
        if w[i] == "(":
            i += 1
        names = []
        while PY_NAME.fullmatch(w[i]) or w[i] == "*":
            j = i
            i += 1
            while t == "import" and w[i] == "." and PY_NAME.fullmatch(w[i+1]):
                i += 2
            names.append("".join(w[j:i]))
            if w[i] == "as" and PY_NAME.fullmatch(w[i+1]):
                i += 2
            if w[i] != ",":
                break
            i += 1
        if not names:
            report(line, "", "unsupported")
        elif prefix:
            link(line, prefix, names)
        else:
            for name in names:
                link(line, name, [])


def import_map(files):
    nodes = sorted(f["path"] for f in files)
    known = set(nodes)
    imports, external, unresolved = [], [], []
    edges = set()
    capped = False

    def record(bucket, line, spec, **details):
        nonlocal capped
        if len(imports) + len(external) + len(unresolved) >= 128:
            if not capped:
                unresolved.append({"from": path, "line": line, "specifier": "", "reason": "limit"})
            capped = True
            return
        bucket.append({"from": path, "line": line, "specifier": spec, **details})
        if "to" in details:
            edges.add((path, details["to"]))

    def report(line, spec, reason):
        record(unresolved, line, spec, reason=reason)

    def js_link(line, spec):
        if not SAFE_SPEC.fullmatch(spec) or spec.startswith("/"):
            return report(line, "", "unsupported")
        if not spec.startswith(("./", "../")) and spec not in (".", ".."):
            return record(external, line, spec)
        parts = path.split("/")[:-1]
        for element in spec.split("/"):
            if element == "..":
                if not parts:
                    return report(line, spec, "outside_root")
                parts.pop()
            elif element not in ("", "."):
                parts.append(element)
        key = "/".join(parts)
        if key in known:
            return record(imports, line, spec, to=key)
        choices = [key + "." + ext for ext in JS_EXT]
        choices += [(key + "/" if key else "") + "index." + ext for ext in JS_EXT]
        if key.endswith(".js"):
            choices += [key[:-3] + suffix for suffix in (".ts", ".tsx")]
        candidates = sorted(set(choices) & known)
        if len(candidates) != 1:
            return report(line, spec, "ambiguous" if candidates else "missing")
        record(imports, line, spec, to=candidates[0])

    def py_link(line, spec, names):
        if not SAFE_SPEC.fullmatch(spec):
            return report(line, "", "unsupported")
        absolute = spec.lstrip(".")
        dots = len(spec) - len(absolute)
        parents = path.split("/")[:-1]
        if dots > len(parents):
            return report(line, spec, "outside_root")
        parts = (parents[:len(parents)-dots+1] if dots else []) + (absolute.split(".") if absolute else [])
        key = "/".join(parts)

        def choices(stem):
            return [stem + ext for ext in (".py", "/__init__.py", ".pyi", "/__init__.pyi") if stem + ext in known]

        targets = choices(key)
        if len(targets) > 1:
            return report(line, spec, "ambiguous")
        found = False
        for n in range(1, len(parts)):
            init = "/".join(parts[:n]) + "/__init__.py"
            if init in known and init != path:
                record(imports, line, spec, to=init)
        if targets and (absolute or targets[0] != path):
            record(imports, line, spec, to=targets[0])
            found = True
        if names and (not targets or "/__init__." in targets[0]):
            for name in names:
                if name == "*":
                    continue
                children = choices(key + "/" + name)
                if children:
                    found = True
                    label = spec + ("." if absolute else "") + name
                    if len(children) > 1:
                        report(line, label, "ambiguous")
                    else:
                        record(imports, line, label, to=children[0])
                elif not absolute and not targets:
                    report(line, spec + name if len(name) < 120 else "", "missing")
                    found = True
        if not found:
            if dots or any(p.startswith(parts[0] + "/") for p in nodes):
                report(line, spec, "missing")
            else:
                record(external, line, spec)

    for f in sorted(files, key=lambda f: f["path"]):
        if capped:
            break
        path = f["path"]
        if path.endswith(".json"):
            continue
        py = path.endswith((".py", ".pyi"))
        tokens = lex(f["text"], py, report)
        if py:
            parse_py(tokens, py_link, report)
        else:
            parse_js(tokens, js_link, report)
    return dict(nodes=nodes, edges=[list(x) for x in sorted(edges)], imports=imports,
                external=external, unresolved=unresolved, scope="SUPPLIED_FILES_ONLY")


def adjacency(nodes, edges):
    graph = {p: [] for p in sorted(nodes)}
    for a, b in sorted(edges):
        graph[a].append(b)
    return graph


def reach(graph, start):
    paths = {start: [start]}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for nxt in graph[cur]:
            if nxt not in paths:
                paths[nxt] = paths[cur] + [nxt]
                queue.append(nxt)
    return paths


def boundaries(nodes, edges):
    graph = adjacency(nodes, edges)
    closure = {n: reach(graph, n) for n in graph}
    groups = []
    owners = {}
    for n in graph:
        if n in owners:
            continue
        group = [m for m in graph if m in closure[n] and n in closure[m]]
        for m in group:
            owners[m] = n
        groups.append(group)
    cycles = [g for g in groups if len(g) > 1 or g[0] in graph[g[0]]]
    deps = {g[0]: {owners[x] for m in g for x in graph[m]} - {g[0]} for g in groups}
    batches, remaining = [], set(deps)
    while remaining:
        ready = [g for g in groups if g[0] in remaining and remaining.isdisjoint(deps[g[0]])]
        batches.append(ready)
        remaining.difference_update(g[0] for g in ready)
    used = {b for a, b in edges}
    return dict(cycles=cycles, batches=batches, entrypoints=[x for x in graph if x not in used],
                leaves=[x for x in graph if not graph[x]])


def change_tests(nodes, edges, changed, tests):
    graph = adjacency(nodes, edges)
    paths = {p: reach(graph, p) for p in graph}
    changes = set(changed)
    affected = [p for p in graph if not changes.isdisjoint(paths[p])]
    selected = sorted(set(tests) & set(affected))
    chains = []
    covered = set()
    # Keep at least one shortest explanation per test and per covered change.
    for test in selected:
        hits = sorted(changes & paths[test].keys(), key=lambda x: (len(paths[test][x]), x))
        for x in hits:
            if x == hits[0] or x not in covered:
                chains.append(dict(test=test, changed=x, path=paths[test][x]))
            covered.add(x)
    return dict(affected=affected, selected_tests=selected, chains=chains,
                uncovered=sorted(changes-covered), unaffected_tests=sorted(set(tests)-set(selected)))


def compute(route, a):
    return {MAP: import_map, BOUNDARIES: boundaries, TESTS: change_tests}[route](**a)


def routes():
    return {r: Route(desc, "Pocket supplied source graph", "local_compute",
                     lambda a, _, r=r: compute(r, a), lambda a, r=r: validate(r, a), input_schema=SCHEMAS[r])
            for r, desc in DESCRIPTIONS.items()}
