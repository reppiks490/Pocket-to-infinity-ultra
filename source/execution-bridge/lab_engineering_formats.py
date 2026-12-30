"""Read supplied structured text into ordinary JSON. No remote references or file resolution."""
import csv
import io
import json
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser

from lab_core import require, tool


def _pairs(items):
    out = dict(items)
    require(len(out) == len(items), "Duplicate object key")
    return out


def _check(value, depth=0):
    require(depth <= 14, "Nesting limit is 14")
    if type(value) is dict:
        require(len(value) <= 512, "Object exceeds 512 keys")
        for key, item in value.items():
            key.encode("utf8")
            _check(item, depth+1)
    elif type(value) is list:
        require(len(value) <= 512, "Array exceeds 512 items")
        for item in value:
            _check(item, depth+1)
    elif type(value) in (int, float):
        require(abs(value) <= 1e12 and math.isfinite(value), "Require finite numbers up to 1e12")
    elif type(value) is str:
        value.encode("utf8")
    return value


def _escape(key):
    return key.replace("~", "~0").replace("/", "~1")


@tool("formats.json_stream", "Split concatenated JSON values into records with Unicode character spans",
      {"text": ' {}[42] true'}, {"values": [{}, [42], True], "spans": [[1, 3], [3, 7], [8, 12]]})
def json_stream(text: str) -> dict:
    decoder = json.JSONDecoder(object_pairs_hook=_pairs)
    values, spans = [], []
    i = 0
    while i < len(text):
        if text[i] in " \n\r\t":
            i += 1
            continue
        value, j = decoder.raw_decode(text, i)
        require(len(values) < 512, "Over 512 values")
        values.append(_check(value))
        spans.append([i, j])
        i = j
    return {"values": values, "spans": spans}


@tool("formats.json_leaves", "Flatten nested object leaves into escaped JSON Pointer paths, retaining empty containers",
      {"document": {"a/b": [{"~": 5}, []]}}, {"fields": {"/a~1b/0/~0": 5, "/a~1b/1": []}})
def json_leaves(document: dict) -> dict:
    out = {}

    def visit(item, path):
        if item and type(item) is dict:
            for k, v in item.items():
                visit(v, path+"/"+_escape(k))
        elif item and type(item) is list:
            for i, v in enumerate(item):
                visit(v, path+"/"+str(i))
        else:
            require(len(out) < 512, "Over 512 leaves")
            out[path] = item
    visit(document, "")
    return {"fields": out}


@tool("formats.json_shapes", "Profile nested JSON type frequencies at paths with array indices collapsed to null",
      {"document": {"x": [1, 2, "3"]}},
      {"paths": [[[], {"object": 1}], [["x"], {"array": 1}], [["x", None], {"number": 2, "string": 1}]]})
def json_shapes(document: dict) -> dict:
    counts = {}
    types = {dict: "object", list: "array", str: "string", bool: "boolean", type(None): "null"}

    def visit(item, path):
        counts.setdefault(path, Counter())[types.get(type(item), "number")] += 1
        require(len(counts) <= 512, "Over 512 paths")
        if type(item) is dict:
            for k, v in sorted(item.items()):
                visit(v, path+(k,))
        elif type(item) is list:
            for v in item:
                visit(v, path+(None,))
    visit(document, ())
    return {"paths": [[list(p), dict(c)] for p, c in counts.items()]}


@tool("formats.merge_patch", "Apply RFC 7396 JSON object merge patch, deleting null-valued members",
      {"document": {"a": {"x": 1, "y": 3}}, "patch": {"a": {"y": None, "z": 4}}},
      {"document": {"a": {"x": 1, "z": 4}}})
def merge_patch(document: dict, patch: dict) -> dict:
    def apply(target, changes):
        result = target.copy() if type(target) is dict else {}
        for k, v in changes.items():
            if v is None:
                result.pop(k, None)
            else:
                result[k] = apply(result.get(k), v) if type(v) is dict else v
        return result
    return {"document": _check(apply(document, patch))}


def _same(a, b):
    if type(a) in (int, float):
        return type(b) in (int, float) and a == b
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys() == b.keys() and all(_same(v, b[k]) for k, v in a.items())
    if type(a) is list:
        return len(a) == len(b) and all(_same(u, v) for u, v in zip(a, b))
    return a == b


@tool("formats.json_patch", "Apply non-root JSON Patch operations add, remove, replace and test to an object atomically",
      {"document": {"items": [2, 4]}, "operations": [{"op": "remove", "path": "/items/0"},
       {"op": "add", "path": "/items/-", "value": 6}]}, {"document": {"items": [4, 6]}})
def json_patch(document: dict, operations: list) -> dict:
    from copy import deepcopy
    result = deepcopy(document)
    for item in operations:
        require(type(item) is dict and item.get("op") in ("add", "remove", "replace", "test"),
                "Use add, remove, replace or test")
        op, path = item["op"], item.get("path")
        require(type(path) is str and path.startswith("/") and not re.search("~(?![01])", path),
                "Use an escaped non-root pointer")
        require(op == "remove" or "value" in item, "Operation requires a value")
        parts = [p.replace("~1", "/").replace("~0", "~") for p in path[1:].split("/")]
        require(len(parts) <= 14, "Path too deep")
        node = result
        for i, key in enumerate(parts):
            final = i == len(parts)-1
            add = final and op == "add"
            if type(node) is list:
                if key == "-" and add:
                    key = len(node)
                else:
                    require(re.fullmatch(r"0|[1-9][0-9]{0,2}", key), "Expected array index")
                    key = int(key)
                require(key < len(node)+int(add), "Array index outside bounds")
            else:
                require(type(node) is dict and (add or key in node), "Unknown object path")
            if not final:
                node = node[key]
            elif op == "test":
                require(_same(node[key], item["value"]), "Patch test failed")
            elif op == "remove":
                del node[key]
            elif add and type(node) is list:
                node.insert(key, deepcopy(item["value"]))
            else:
                node[key] = deepcopy(item["value"])
        _check(result)
    return {"document": result, "applied": len(operations)}


@tool("formats.csv_audit", "Diagnose irregular CSV record widths, empty headings and duplicate header names",
      {"text": "a,a,\n1,2\n3,4,5"}, {"ragged": [[2, 2]], "duplicate": ["a"], "blankHeaders": [2]})
def csv_audit(text: str, delimiter: str = ",") -> dict:
    require(len(delimiter) == 1 and delimiter not in '\r\n"\x00', "Use one delimiter")
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    try:
        header = next(reader, None)
        require(header and len(header) <= 512, "Supply a header with up to 512 fields")
        ragged, total = [], 0
        for total, row in enumerate(reader, 1):
            if len(row) != len(header):
                ragged.append([reader.line_num, len(row)])
                require(len(ragged) <= 512, "Over 512 ragged rows")
    except csv.Error:
        require(False, "Malformed CSV quoting")
    return {"columns": len(header), "rows": total, "ragged": ragged,
            "duplicate": sorted(k for k, n in Counter(header).items() if n > 1),
            "blankHeaders": [i for i, s in enumerate(header) if not s.strip()]}


def _xml(text):
    require(not re.search(r"<!\s*(?:DOCTYPE|ENTITY)|\x00", text, re.I), "DTD and entities are disabled")
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        require(False, "Malformed XML")
    work = [(root, 1)]
    count = 0
    while work:
        node, depth = work.pop()
        count += 1
        require(count <= 1024 and depth <= 32 and len(node.tag) <= 200 and len(node.attrib) <= 128,
                "XML structure exceeds size limits")
        work.extend((child, depth+1) for child in node)
    return root


@tool("formats.xml_records", "Read direct child XML records into flat rows with @ attributes and unique scalar elements",
      {"text": '<r><row id="a"><v>12</v></row></r>', "tag": "row"},
      {"rows": [{"@id": "a", "v": "12"}]})
def xml_records(text: str, tag: str) -> dict:
    rows = []
    for node in _xml(text):
        if node.tag != tag:
            continue
        row = {"@"+k: v for k, v in node.attrib.items()}
        require(not (node.text or "").strip(), "Record must contain fields only")
        for child in node:
            require(not len(child) and not child.attrib and child.tag not in row and not (child.tail or "").strip(),
                    "Require flat, unique scalar child fields")
            row[child.tag] = child.text or ""
        rows.append(row)
    require(len(rows) <= 512, "Over 512 XML records")
    return {"rows": rows}


@tool("formats.xml_profile", "Inventory XML element and attribute names, expanded namespaces, counts and depth",
      {"text": '<r><a x="y"/><a/></r>'}, {"tags": {"r": 1, "a": 2}, "maxDepth": 2, "attributes": {"x": 1}})
def xml_profile(text: str) -> dict:
    root = _xml(text)
    tags, attrs, maximum = Counter(), Counter(), 1
    stack = [(root, 1)]
    while stack:
        node, depth = stack.pop()
        tags[node.tag] += 1
        attrs.update(node.attrib.keys())
        maximum = max(maximum, depth)
        stack.extend((child, depth+1) for child in node)
    return {"root": root.tag, "tags": dict(tags), "attributes": dict(attrs), "maxDepth": maximum}


class _Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.hidden = []
        self.table_depth = 0
        self.tables = []
        self.row = None
        self.cell = None
        self.irregular = False
        self.links = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "template"):
            self.hidden.append(tag)
        if self.hidden:
            return
        values = dict(attrs)
        if tag in ("p", "li", "div", "br", "td", "th", "tr", "h1", "h2", "h3", "section", "article"):
            self.handle_data(" ")
        if tag == "a" and "href" in values:
            self.links.append(values["href"])
        if tag == "img":
            self.images.append([values.get("src"), values.get("alt")])
        if tag == "table":
            if self.table_depth:
                self.irregular = True
            self.table_depth += 1
            self.tables.append([])
        elif self.table_depth and tag == "tr":
            if self.row is not None:
                self.irregular = True
            self.row = []
        elif self.table_depth and tag in ("td", "th"):
            if self.cell is not None or self.row is None or {"colspan", "rowspan"} & values.keys():
                self.irregular = True
            self.cell = []

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)
            if self.cell is not None:
                self.cell.append(data)

    def handle_endtag(self, tag):
        if self.hidden:
            if self.hidden[-1] == tag:
                self.hidden.pop()
            return
        if self.table_depth:
            if tag in ("td", "th") and self.row is not None and self.cell is not None:
                self.row.append(" ".join("".join(self.cell).split()))
                self.cell = None
            elif tag == "tr" and self.row is not None:
                if self.cell is not None:
                    self.irregular = True
                self.tables[-1].append(self.row)
                self.row = None
            elif tag == "table":
                self.table_depth -= 1
                if self.row is not None:
                    self.irregular = True
        if tag in ("p", "li", "div", "tr", "h1", "h2", "h3", "section", "article"):
            self.handle_data(" ")


def _html(text):
    reader = _Reader()
    try:
        reader.feed(text)
        reader.close()
    except AssertionError:
        require(False, "Malformed HTML declaration")
    return reader


@tool("formats.html_text", "Extract collapsed HTML text and decode character references, omitting scripts, styles and templates",
      {"text": "<p>A &amp; B</p><style>x{}</style>after"}, {"text": "A & B after"})
def html_text(text: str) -> dict:
    return {"text": " ".join("".join(_html(text).text).split())}


@tool("formats.html_tables", "Extract simple explicitly closed HTML table rows without row or column spans",
      {"text": "<table><tr><td>1</td><td>X</td></tr></table>"}, {"tables": [[["1", "X"]]]})
def html_tables(text: str) -> dict:
    reader = _html(text)
    require(not reader.irregular and reader.table_depth == 0, "Use flat tables with explicit closing tags")
    return {"tables": _check(reader.tables)}


@tool("formats.html_references", "List literal HTML href and image sources with missing alt text indices without fetching resources",
      {"text": '<a href="#a">read</a><img src="pic.png">'}, {"links": ["#a"], "missingAlt": [0]})
def html_references(text: str) -> dict:
    reader = _html(text)
    require(max(len(reader.links), len(reader.images)) <= 512, "Over 512 references")
    return {"links": reader.links, "images": reader.images,
            "missingAlt": [i for i, (_, alt) in enumerate(reader.images) if alt is None]}


@tool("formats.unicode_inventory", "Inspect Unicode code points, names, general categories and UTF-8 byte offsets",
      {"text": "éA"}, {"offsets": [0, 2], "codepoints": ["U+00E9", "U+0041"], "categories": ["Ll", "Lu"]})
def unicode_inventory(text: str) -> dict:
    require(len(text) <= 512, "Supply at most 512 code points")
    offsets, n = [], 0
    for c in text:
        offsets.append(n)
        n += len(c.encode())
    return {"offsets": offsets, "bytes": n, "codepoints": [f"U+{ord(c):04X}" for c in text],
            "names": [unicodedata.name(c, "") for c in text], "categories": [unicodedata.category(c) for c in text]}


@tool("formats.normalization", "Apply a Unicode normalization form and identify newly colliding distinct labels",
      {"labels": ["e\u0301", "é", "X"]}, {"normalized": ["é", "é", "X"], "collisions": [[0, 1]]})
def normalization(labels: list[str], form: str = "NFC") -> dict:
    require(form in ("NFC", "NFD", "NFKC", "NFKD"), "Use NFC, NFD, NFKC or NFKD")
    require(all(len(label) <= 2048 for label in labels), "Use labels up to 2048 code points")
    values = [unicodedata.normalize(form, x) for x in labels]
    groups = {}
    for i, s in enumerate(values):
        groups.setdefault(s, []).append(i)
    return {"normalized": values, "collisions": [idx for idx in groups.values() if len({labels[i] for i in idx}) > 1],
            "changed": [i for i, x in enumerate(labels) if x != values[i]]}


@tool("formats.line_endings", "Audit mixed CRLF, LF and CR terminators, final newline and trailing whitespace",
      {"text": "one \r\ntwo\nthree"}, {"crlf": 1, "lf": 1, "cr": 0, "trailing": [1], "finalNewline": False})
def line_endings(text: str) -> dict:
    crlf = text.count("\r\n")
    lines = re.split(r"\r\n|[\r\n]", text)
    trailing = [i for i, line in enumerate(lines, 1) if line.endswith((" ", "\t"))]
    require(len(trailing) <= 512, "Over 512 lines with trailing whitespace")
    return {"crlf": crlf, "lf": text.count("\n")-crlf, "cr": text.count("\r")-crlf,
            "trailing": trailing, "finalNewline": text.endswith(("\r", "\n"))}


@tool("formats.unfold", "Unfold space or tab continuation lines in calendar and vCard text with original line ranges",
      {"text": "NOTE:First\r\n part\r\nEND:VCARD"},
      {"lines": ["NOTE:Firstpart", "END:VCARD"], "ranges": [[1, 2], [3, 3]]})
def unfold(text: str) -> dict:
    lines, ranges = [], []
    for i, line in enumerate(text.splitlines(), 1):
        if line.startswith((" ", "\t")):
            require(lines, "Unexpected initial continuation")
            lines[-1].append(line[1:])
            ranges[-1][1] = i
        else:
            lines.append([line])
            ranges.append([i, i])
            require(len(lines) <= 512, "Over 512 logical lines")
    return {"lines": ["".join(parts) for parts in lines], "ranges": ranges}


@tool("formats.bibtex_keys", "Index line-start BibTeX entry declarations by type and report duplicate citation keys",
      {"text": "@article{A,\n}\n@book{A,\n}"}, {"entries": [[1, "article", "A"], [3, "book", "A"]], "duplicate": ["A"]})
def bibtex_keys(text: str) -> dict:
    entries = []
    for i, line in enumerate(text.splitlines(), 1):
        m = re.match(r"\s*@([A-Za-z]+)\s*[{(]\s*([^\s,{}()]+)\s*,", line)
        if m and m[1].lower() not in ("comment", "preamble", "string"):
            entries.append([i, m[1].lower(), m[2]])
    require(len(entries) <= 512, "Over 512 entries")
    freq = Counter(k for _, _, k in entries)
    return {"entries": entries, "duplicate": sorted(k for k, n in freq.items() if n > 1)}


@tool("formats.rst_sections", "Index underlined reStructuredText headings and assign levels by adornment order",
      {"text": "Guide\n=====\n\nUse\n---"}, {"headings": [[1, 1, "Guide"], [4, 2, "Use"]]})
def rst_sections(text: str) -> dict:
    lines = text.splitlines()
    headings, levels = [], {}
    for i, (title, mark) in enumerate(zip(lines, lines[1:]), 1):
        if title.strip() and title == title.lstrip() and len(mark.rstrip()) >= len(title.rstrip()) and \
                re.fullmatch(r"([=~^*+#\-:.])\1+", mark.rstrip()) and any(c.isalnum() for c in title):
            level = levels.setdefault(mark[0], len(levels)+1)
            headings.append([i, level, title.rstrip()])
    require(len(headings) <= 512, "Over 512 headings")
    return {"headings": headings, "adornments": levels}


@tool("formats.a1_range", "Decode an Excel A1 rectangle into zero-based half-open row and column bounds and cell count",
      {"address": "$B$3:D5"}, {"rows": [2, 5], "columns": [1, 4], "cells": 9})
def a1_range(address: str) -> dict:
    def parse(cell):
        match = re.fullmatch(r"\$?([A-Za-z]{1,3})\$?([1-9][0-9]{0,6})", cell)
        require(match, "Supply a worksheet cell like A1")
        column = 0
        for c in match[1].upper():
            column = 26*column + ord(c)-64
        row = int(match[2])
        require(row <= 1048576 and column <= 16384, "Address exceeds worksheet bounds")
        return row, column
    parts = address.split(":")
    require(len(parts) in (1, 2), "Supply one cell or one range")
    r1, c1 = parse(parts[0])
    r2, c2 = parse(parts[-1])
    require(r1 <= r2 and c1 <= c2, "Supply bounds from top left to bottom right")
    return {"rows": [r1-1, r2], "columns": [c1-1, c2], "cells": (r2-r1+1)*(c2-c1+1)}


@tool("formats.localized_decimal", "Parse grouped decimal text with explicit decimal and thousands separators into exact canonical strings",
      {"values": ["1.205,70", "-9,3", "1.23"], "decimal": ",", "thousands": "."},
      {"parsed": ["1205.70", "-9.3", None], "invalid": [2]})
def localized_decimal(values: list[str], decimal: str, thousands: str) -> dict:
    require(decimal in (".", ",") and thousands in (".", ",", " ", "'", "\u00a0", "\u202f") and decimal != thousands,
            "Choose distinct decimal and grouping signs")
    pattern = re.compile(r"([+-]?)([0-9]+|[0-9]{1,3}(?:"+re.escape(thousands)+r"[0-9]{3})+)"
                         r"(?:"+re.escape(decimal)+r"([0-9]+))?")
    parsed, invalid = [], []
    for i, s in enumerate(values):
        match = pattern.fullmatch(s.strip())
        if not match:
            parsed.append(None)
            invalid.append(i)
        else:
            whole = match[2].replace(thousands, "").lstrip("0") or "0"
            parsed.append(("-" if match[1] == "-" else "")+whole+("."+match[3] if match[3] else ""))
    return {"parsed": parsed, "invalid": invalid}


@tool("formats.delimiter", "Infer rectangular delimiter candidates for quoted tables, preserving ambiguous cases",
      {"text": 'a;b;c\n1;"two, too";3'}, {"delimiter": ";", "candidates": [[";", 3, 2]]})
def delimiter(text: str) -> dict:
    candidates = []
    for delim in (",", ";", "\t", "|"):
        widths = []
        try:
            for row in csv.reader(io.StringIO(text, newline=""), delimiter=delim, strict=True):
                if row:
                    widths.append(len(row))
        except csv.Error:
            continue
        if len(widths) > 1 and min(widths) == max(widths) > 1:
            candidates.append([delim, widths[0], len(widths)])
    return {"delimiter": candidates[0][0] if len(candidates) == 1 else None, "candidates": candidates}


@tool("formats.logfmt", "Parse logs of key=value fields with JSON-quoted string values and unique keys per line",
      {"text": 'event=finish ms=43 note="all clear"'}, {"rows": [{"event": "finish", "ms": "43", "note": "all clear"}]})
def logfmt(text: str) -> dict:
    rows, decoder = [], json.JSONDecoder()
    for no, line in enumerate(text.splitlines(), 1):
        row, i = {}, 0
        while i < len(line):
            if line[i].isspace():
                i += 1
                continue
            key = re.compile(r"([\w.-]+)=").match(line, i)
            require(key and key[1] not in row, f"Expected a unique key on line {no}")
            i = key.end()
            if line[i:i+1] == '"':
                value, i = decoder.raw_decode(line, i)
                require(i == len(line) or line[i].isspace(), "Missing field separator")
            else:
                start = i
                while i < len(line) and not line[i].isspace():
                    i += 1
                value = line[start:i]
            row[key[1]] = value
        if row:
            rows.append(row)
    return {"rows": _check(rows)}


@tool("formats.json_key_audit", "Report repeated JSON member names before a conventional parser would discard earlier entries",
      {"text": '{"k":0,"k":1,"obj":{"a":7,"a":2}}'}, {"duplicates": {"a": 1, "k": 1}, "objects": 2})
def json_key_audit(text: str) -> dict:
    duplicates = Counter()
    objects = 0

    def audit(items):
        nonlocal objects
        objects += 1
        counts = Counter(k for k, _ in items)
        for k, n in counts.items():
            k.encode("utf8")
            if n > 1:
                duplicates[k] += n-1
        return None

    def nonfinite(_):
        require(False, "Nonfinite JSON number")
    json.loads(text, object_pairs_hook=audit, parse_constant=nonfinite)
    return {"duplicates": dict(duplicates), "objects": objects}


@tool("formats.header_repair", "Create unique lowercase identifier columns from messy table headers with deterministic collision suffixes",
      {"headers": ["Order ID", "Order-ID", "2025", ""]},
      {"names": ["order_id", "order_id_2", "col_2025", "col"]})
def header_repair(headers: list[str]) -> dict:
    names, taken = [], set()
    for raw in headers:
        base = re.sub(r"[^a-z0-9]+", "_", raw.lower()).strip("_") or "col"
        if base[0].isdigit():
            base = "col_"+base
        name = base
        index = 1
        while name in taken:
            index += 1
            name = f"{base}_{index}"
        taken.add(name)
        names.append(name)
    return {"names": names, "changed": [i for i, pair in enumerate(zip(headers, names)) if pair[0] != pair[1]]}


@tool("formats.ragged_transpose", "Transpose unequal-length record arrays with a presence map that distinguishes missing cells from null",
      {"rows": [[1, None], [2]]}, {"columns": [[1, 2], [None, None]], "present": [[True, True], [True, False]]})
def ragged_transpose(rows: list) -> dict:
    require(rows and all(type(row) is list for row in rows), "Use row arrays")
    width = max(map(len, rows))
    require(width*len(rows) <= 8000, "Transposed result exceeds 8000 cells")
    return {"columns": [[r[i] if i < len(r) else None for r in rows] for i in range(width)],
            "present": [[i < len(r) for r in rows] for i in range(width)]}
