"""Bounded, reversible JSON tree operations.

The concept of flattening nested objects is also illustrated by the inert
hughsk/flat selection at 1d68e1d06c0210cff31e5c61ac177f3e2d3fa564 under
portable/REA/upstream. This independent Python format uses RFC 6901 pointers,
one explicit type per node and container sizes. No source snapshot is run.

Object member order is immaterial. Floats, integers, booleans, null, empty
keys, empty containers and numeric object keys round-trip distinctly. The
Pocket limits on keys, depth, sizes and finite numbers apply throughout.
"""
from copy import deepcopy
import re

from lab_core import MAX_INPUT, MAX_RESULT, canonical, inspect_value, require, tool


_KINDS = {dict: "object", list: "array", str: "string", int: "integer",
          float: "number", bool: "boolean", type(None): "null"}
_MISSING = object()
_RESERVED = frozenset({"__proto__", "prototype", "constructor", "$ref"})


def _key(key):
    require(type(key) is str and key not in _RESERVED, "Use a permitted object member name")
    return key


def _path(parts):
    return "".join("/"+part.replace("~", "~0").replace("/", "~1") for part in parts)


def _parts(path):
    require(type(path) is str and (not path or path.startswith("/")) and not re.search("~(?![01])", path),
            "Use an RFC 6901 pointer with ~0 for tilde and ~1 for slash")
    require(path.count("/") <= 14, "Pointer exceeds 14 levels")
    return tuple(_key(k.replace("~1", "/").replace("~0", "~")) for k in path.split("/")[1:])


def _index(key):
    require(re.fullmatch(r"0|[1-9][0-9]{0,2}", key), "Use a canonical array index, starting at zero")
    return int(key)


def _get(root, parts):
    node = root
    for key in parts:
        if type(node) is list:
            i = _index(key)
            if i >= len(node):
                return _MISSING
            node = node[i]
        elif type(node) is dict and key in node:
            node = node[key]
        else:
            return _MISSING
    return node


def _children(node):
    if type(node) is dict:
        return ((key, node[key]) for key in sorted(node))
    return ((str(i), value) for i, value in enumerate(node))


def _checked(value):
    inspect_value(value, {}, "document")
    require(len(canonical(value)) <= MAX_INPUT, "Generated document exceeds 32 KiB")
    return value


@tool("tree.flatten",
      "Encode a JSON object or pointed subtree as reversible [pointer, type, size or value] rows with explicit containers",
      {"document": {"a/b": {"0": [], "~": False}}},
      {"nodes": [["", "object", 1], ["/a~1b", "object", 2], ["/a~1b/0", "array", 0],
                 ["/a~1b/~0", "boolean", False]]})
def flatten(document: dict, pointer: str = ""):
    """A subtree has its own empty root pointer, including a scalar or array.
    Limit the table to one valid tree.unflatten request, even for long keys.
    """
    root = _get(_checked(document), _parts(pointer))
    require(root is not _MISSING, "Subtree pointer does not exist")
    rows = []
    size = len(canonical({"nodes": []}))

    def visit(value, parts):
        nonlocal size
        container = type(value) in (list, dict)
        row = [_path(parts), _KINDS[type(value)], len(value) if container else value]
        size += len(canonical(row)) + int(bool(rows))
        require(len(rows) < 512 and size <= MAX_INPUT, "Select a subtree with up to 512 rows fitting 32 KiB")
        rows.append(row)
        if container:
            for key, child in _children(value):
                visit(child, parts+(key,))

    visit(root, ())
    return dict(nodes=rows, count=len(rows), root_type=rows[0][1])


@tool("tree.unflatten",
      "Reconstruct an unordered typed pointer table and reject duplicate paths, missing parents, size mismatches and array holes",
      {"nodes": [["/0", "string", "first"], ["", "array", 2], ["/1", "null", None]]},
      {"document": ["first", None], "root_type": "array"})
def unflatten(nodes: list[list]):
    require(1 <= len(nodes) <= 512, "Supply 1–512 typed pointer rows")
    values, sizes = {}, {}
    for row in nodes:
        require(type(row) is list and len(row) == 3, "Each row needs pointer, type and size or value")
        path, kind, payload = row
        parts = _parts(path)
        require(parts not in values, "Duplicate node pointer")
        if kind in ("object", "array"):
            require(type(payload) is int and 0 <= payload <= 512, "Use a container size of 0–512")
            sizes[parts] = payload
            values[parts] = {} if kind == "object" else []
        else:
            require(type(kind) is str and type(payload) not in (list, dict) and _KINDS.get(type(payload)) == kind,
                    "Scalar type must match string, integer, number, boolean or null")
            values[parts] = payload
    require(() in values, "A row with the empty root pointer is required")
    require(sum(sizes.values()) == len(nodes)-1, "Container sizes must account for every non-root row")
    # Reserve only after validating the total. Children may precede parents.
    for parts, size in sizes.items():
        if type(values[parts]) is list:
            values[parts].extend([_MISSING]*size)
    for parts, value in values.items():
        if not parts:
            continue
        require(parts[:-1] in sizes, "Every non-root node requires an explicit container parent")
        parent = values[parts[:-1]]
        key = parts[-1]
        if type(parent) is list:
            i = _index(key)
            require(i < len(parent) and parent[i] is _MISSING, "Array index outside its declared shape")
            parent[i] = value
        else:
            parent[key] = value
    for parts, size in sizes.items():
        node = values[parts]
        require(len(node) == size and (type(node) is dict or all(x is not _MISSING for x in node)),
                "A container is missing children or has extra members")
    root = _checked(values[()])
    return dict(document=root, root_type=_KINDS[type(root)], count=len(nodes))


def _same(a, b):
    # Canonical JSON keeps booleans, integer/float representations and signed
    # zero distinct, including at arbitrary nested positions.
    if a is _MISSING or b is _MISSING:
        return a is b
    return canonical(a) == canonical(b)


def _slot(value):
    return [] if value is _MISSING else [value]


def _read_slot(slot):
    require(type(slot) is list and len(slot) <= 1, "Use [] for missing and [value] for present")
    return slot[0] if slot else _MISSING


def _separate(paths):
    unique = set(paths)
    require(len(unique) == len(paths), "Duplicate target pointer")
    require(not any(path[:i] in unique for path in paths for i in range(len(path))),
            "A target cannot be inside another target")


@tool("tree.diff",
      "Compute reversible typed edits between objects with [] for absent, [value] for present and whole-array replacement on resize",
      {"before": {"a": [1, None], "b": True}, "after": {"a": [1, 4], "c": False}},
      {"changes": [{"path": "/a/1", "before": [None], "after": [4]},
                   {"path": "/b", "before": [True], "after": []},
                   {"path": "/c", "before": [], "after": [False]}]})
def diff(before: dict, after: dict):
    """Emit independent slot substitutions in deterministic tree order."""
    changes = []
    size = 0

    def visit(a, b, path):
        nonlocal size
        if _same(a, b):
            return
        if type(a) is dict and type(b) is dict:
            for key in sorted(a.keys() | b.keys()):
                visit(a.get(key, _MISSING), b.get(key, _MISSING), path+(key,))
        elif type(a) is list and type(b) is list and len(a) == len(b):
            for i, (old, new) in enumerate(zip(a, b)):
                visit(old, new, path+(str(i),))
        else:
            row = dict(path=_path(path), before=_slot(a), after=_slot(b))
            size += len(canonical(row))
            require(len(changes) < 512 and size <= MAX_INPUT, "Use smaller trees for a reversible edit set")
            changes.append(row)

    visit(_checked(before), _checked(after), ())
    inspect_value(changes, {}, "changes")
    for doc, reverse in ((before, False), (after, True)):
        require(len(canonical(dict(document=doc, changes=changes, reverse=reverse))) <= MAX_INPUT,
                "Apply the diff to smaller subtrees so edits fit both forward and reverse requests")
    return dict(changes=changes, count=len(changes))


@tool("tree.apply_changes",
      "Apply or reverse a typed tree diff atomically after checking every old value and rejecting overlapping paths",
      {"document": {"x": [1, True]}, "changes": [{"path": "/x/1", "before": [True], "after": [None]}]},
      {"document": {"x": [1, None]}, "applied": 1})
def apply_changes(document: dict, changes: list[dict], reverse: bool = False):
    """Validate against a single starting version. A resize replaces the array."""
    _checked(document)
    edits = []
    for edit in changes:
        require(type(edit) is dict and set(edit) == {"path", "before", "after"},
                "Every edit requires path, before and after")
        parts = _parts(edit["path"])
        require(parts, "Use a non-root pointer for each edit")
        old, new = _read_slot(edit["before"]), _read_slot(edit["after"])
        if reverse:
            old, new = new, old
        require(not _same(old, new), "An edit must change the slot")
        parent = _get(document, parts[:-1])
        require(type(parent) in (dict, list), "Missing container for edit")
        if type(parent) is list:
            require(old is not _MISSING and new is not _MISSING, "Replace an entire array to resize it")
        require(_same(_get(document, parts), old), "Edit precondition failed. Review the current document.")
        edits.append((parts, new))
    _separate([path for path, _ in edits])
    result = deepcopy(document)
    for parts, value in edits:
        parent = _get(result, parts[:-1])
        key = _index(parts[-1]) if type(parent) is list else parts[-1]
        if value is _MISSING:
            del parent[key]
        else:
            parent[key] = deepcopy(value)
    return dict(document=_checked(result), applied=len(edits), reverse=reverse)


@tool("tree.merge_three_way",
      "Merge edits to a shared JSON base, combining independent object fields and reporting conflicting changes with arrays atomic",
      {"base": {"team": {"n": 1}}, "left": {"team": {"n": 2}}, "right": {"team": {"n": 1, "lead": "Ana"}}},
      {"clean": True, "document": {"team": {"n": 2, "lead": "Ana"}}, "conflicts": []})
def merge_three_way(base: dict, left: dict, right: dict):
    """Conflicts use the same [] / [value] presence slots as tree.diff.
    A conflict suppresses the merged document, avoiding implicit winners.
    """
    conflicts = []
    size = 0

    def merge(original, a, b, parts):
        nonlocal size
        if _same(a, b) or _same(b, original):
            return a
        if _same(a, original):
            return b
        if type(a) is dict and type(b) is dict and (original is _MISSING or type(original) is dict):
            original = {} if original is _MISSING else original
            result = {}
            for key in sorted(original.keys() | a.keys() | b.keys()):
                child = merge(original.get(key, _MISSING), a.get(key, _MISSING),
                              b.get(key, _MISSING), parts+(key,))
                if child is not _MISSING:
                    result[key] = child
            return result
        row = dict(path=_path(parts), base=_slot(original), left=_slot(a), right=_slot(b))
        size += len(canonical(row))
        require(size < MAX_RESULT and len(conflicts) < 512, "Too many conflicts. Merge smaller subtrees.")
        conflicts.append(row)
        return _MISSING

    result = merge(_checked(base), _checked(left), _checked(right), ())
    if conflicts:
        return dict(clean=False, conflicts=conflicts, conflict_count=len(conflicts))
    return dict(clean=True, conflicts=[], conflict_count=0, document=_checked(result))


@tool("tree.relocate",
      "Move or swap object members simultaneously using [source, destination] pointers without overwriting unrelated data",
      {"document": {"raw": {"a/b": 3}, "clean": {}}, "moves": [["/raw/a~1b", "/clean/total"]]},
      {"document": {"raw": {}, "clean": {"total": 3}}, "moved": 1})
def relocate(document: dict, moves: list[list[str]]):
    """Object members may be nested in arrays. No parent is created or moved
    by a separate operation. A destination may exist only if it also moves.
    """
    _checked(document)
    require(1 <= len(moves) <= 256, "Supply 1 to 256 move pairs")
    sources, destinations = [], []
    for move in moves:
        require(type(move) is list and len(move) == 2, "Use pairs of source and destination pointers")
        source, target = map(_parts, move)
        require(source and target and source != target, "Use distinct, non-root pointers")
        require(type(_get(document, source[:-1])) is dict and type(_get(document, target[:-1])) is dict,
                "Source and destination must be members of existing objects")
        require(_get(document, source) is not _MISSING, "Source member does not exist")
        sources.append(source)
        destinations.append(target)
    _separate(sources)
    _separate(destinations)
    _separate(list(set(sources+destinations)))
    require(all(path in sources or _get(document, path) is _MISSING for path in destinations),
            "Destination would overwrite a member that was not moved")
    result = deepcopy(document)
    values = [_get(result, path[:-1]).pop(path[-1]) for path in sources]
    for dest, value in zip(destinations, values):
        _get(result, dest[:-1])[dest[-1]] = value
    return dict(document=_checked(result), moved=len(moves))


def _matches(document, path):
    """Each segment is a literal key or canonical index string. Null expands
    one level of an array or object. Invalid traversal never matches silently.
    """
    require(type(path) is list and len(path) <= 14, "Supply a path of up to 14 segments")
    for key in path:
        if key is not None:
            _key(key)

    def walk(node, parts):
        if len(parts) == len(path):
            yield parts, node
            return
        require(type(node) in (list, dict), "Path traverses a scalar")
        key = path[len(parts)]
        if key is None:
            for label, child in _children(node):
                yield from walk(child, parts+(label,))
        else:
            child = _get(node, (key,))
            require(child is not _MISSING, "Path is missing a required segment")
            yield from walk(child, parts+(key,))

    yield from walk(document, ())


@tool("tree.extract",
      "Expand nested records using null wildcard segments and project relative pointers into columns, tracking missing cells separately",
      {"document": {"orders": [{"lines": [{"a/b": 2}, {"a/b": None}]}, {"lines": [{}]}]},
       "path": ["orders", None, "lines", None], "columns": {"qty": "/a~1b"}},
      {"rows": [{"qty": 2}, {"qty": None}, {}], "missing": {"qty": [2]},
       "pointers": ["/orders/0/lines/0", "/orders/0/lines/1", "/orders/1/lines/0"]})
def extract(document: dict, path: list, columns: dict, strict: bool = False):
    """Missing cells are absent in rows. An explicit null remains present.
    An empty relative pointer selects the whole record, even a scalar.
    """
    require(1 <= len(columns) <= 32, "Supply 1 to 32 column names and relative JSON pointers")
    selectors = {_key(name): _parts(ptr) for name, ptr in sorted(columns.items())}
    rows, pointers, missing = [], [], {}
    size = 0
    for parts, record in _matches(_checked(document), path):
        require(len(rows) < 512, "Select at most 512 rows")
        row = {}
        for name, field in selectors.items():
            value = _get(record, field)
            if value is _MISSING:
                require(not strict, "A required column is missing")
                missing.setdefault(name, []).append(len(rows))
            else:
                row[name] = value
        pointer = _path(parts)
        size += len(canonical(row))+len(canonical(pointer))
        require(size < MAX_RESULT, "Selected records are too large. Use fewer columns or records.")
        rows.append(row)
        pointers.append(pointer)
    return dict(rows=rows, pointers=pointers, missing=missing, count=len(rows))


@tool("tree.redact",
      "Mask selected subtrees in memory using literal key segments and null wildcards, failing on unresolved paths",
      {"document": {"people": [{"id": 1, "email": "a"}, {"id": 2, "email": "b"}]},
       "paths": [["people", None, "email"]]},
      {"document": {"people": [{"id": 1, "email": "[redacted]"}, {"id": 2, "email": "[redacted]"}]},
       "masked": 2})
def redact(document: dict, paths: list[list], replacement: str = "[redacted]"):
    """Only the named locations are masked. No inference about sensitive data
    elsewhere. Unmatched, duplicate and overlapping targets are rejected.
    """
    _checked(document)
    require(1 <= len(paths) <= 64 and len(replacement) <= 128, "Use 1–64 paths and a short replacement")
    targets, counts = [], []
    for path in paths:
        require(path, "Specify a non-root path")
        before = len(targets)
        for parts, _ in _matches(document, path):
            require(len(targets) < 512, "Specify at most 512 targets")
            targets.append(parts)
        require(len(targets) > before, "A path did not select any values")
        counts.append(len(targets)-before)
    _separate(targets)
    result = deepcopy(document)
    for parts in targets:
        parent = _get(result, parts[:-1])
        key = _index(parts[-1]) if type(parent) is list else parts[-1]
        parent[key] = replacement
    return dict(document=_checked(result), masked=len(targets), matches_by_path=counts)
