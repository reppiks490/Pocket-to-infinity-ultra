"""Portable task reports. Verification proves internal consistency, not authorship."""
import base64
import csv
import hashlib
import io
import math
import re
import struct
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from html import escape

from .local import ROUTES
from .local.contracts import Refused, canonical, inspect_input, load_json

MAX_ZIP = 6 * 1024 * 1024
MAX_MEMBERS = 20
REPORTS = {"report.md", "report.html", "report.json"}


def _check(ok):
    if not ok:
        raise Refused("Invalid, unsafe or oversized report data.")


def _sha(blob):
    return hashlib.sha256(blob).hexdigest()


def _inventory(members):
    return {k: {"bytes": len(v), "sha256": _sha(v)} for k, v in members.items()}


def _name(name, ext):
    _check(type(name) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}\." + ext, name))
    _check(not re.fullmatch(r"con|prn|aux|nul|com\d|lpt\d", name.split(".")[0], re.I))
    return name


# Only the SVG vocabulary emitted by the local renderers is supported.
_SVG = "{http://www.w3.org/2000/svg}"
_TAGS = {_SVG + tag for tag in "title text g rect path circle polygon polyline line".split()}
_ATTR = {
    "role": "img", "font-family": "sans-serif", "text-anchor": "middle|end|start",
    "stroke-linejoin": "round", "transform": r"rotate\([0-9 .-]+\)",
    "d": "[0-9MLHVZC ,.z-]+", "points": "[0-9 ,.-]+",
    "stroke": "none|#[0-9a-fA-F]{6}", "fill": "none|#[0-9a-fA-F]{6}",
    "aria-label": ".{0,256}", "viewBox": "[0-9 .-]+", "stroke-dasharray": "[0-9 .-]+"
}
for _attr in ("x y x1 y1 x2 y2 rx cx cy r width height font-size stroke-width stroke-opacity "
              "stroke-dashoffset fill-opacity").split():
    _ATTR[_attr] = r"-?[0-9]+(?:\.[0-9]+)?%?"


def _svg(blob):
    _check(type(blob) is bytes and 0 < len(blob) <= 250000)
    text = blob.decode("utf-8")
    _check(text.startswith('<svg xmlns="http://www.w3.org/2000/svg"') and
           "<!" not in text and "<?" not in text and "\0" not in text)
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        raise Refused("Malformed chart.") from None
    _check(root.tag == _SVG + "svg")
    for key in ("width", "height"):
        _check(re.fullmatch("[0-9]{1,4}", root.get(key, "")) and 0 < int(root.get(key)) <= 4096)
    stack = [(root, 0)]
    while stack:
        element, depth = stack.pop()
        _check(depth <= 12 and (element is root or element.tag in _TAGS))
        inspect_input(element.text)
        for key, value in element.attrib.items():
            _check(key in _ATTR and re.fullmatch(_ATTR[key], value))
            if key == "aria-label":
                inspect_input(value)
        stack.extend((child, depth + 1) for child in element)
    return blob


def validate_chart(result):
    _check(type(result) is dict and type(result.get("file")) is dict)
    file = result["file"]
    _name(file.get("name"), "svg")
    data = file.get("base64")
    _check(file.get("mime") == "image/svg+xml" and type(data) is str and len(data) <= 333336)
    try:
        blob = base64.b64decode(data, validate=True)
    except ValueError:
        raise Refused("Invalid chart encoding.") from None
    _check(type(result.get("bytes")) is int and result["bytes"] == len(blob))
    for record in (file, result):
        if "sha256" in record:
            _check(_sha(blob) == record["sha256"])
    return _svg(blob)


def _cell(value):
    _check(value is None or type(value) in (str, int, float, bool))
    _check(type(value) is not float or math.isfinite(value))
    s = "" if value is None else str(value)
    _check(len(s) <= 32768)
    inspect_input(s)
    # Preserve plain signed numbers. Block formulas after whitespace or a hidden BOM.
    test = unicodedata.normalize("NFKC", s).replace("\ufeff", "").lstrip()
    if test.startswith(("=", "+", "-", "@")) and not re.fullmatch(r"[+-][0-9]+(?:\.[0-9]+)?", s):
        return "'" + s
    return s


def _csv(rows):
    _check(type(rows) is list and 1 <= len(rows) <= 2001)
    out = io.StringIO(newline="")
    writer = csv.writer(out, quoting=csv.QUOTE_ALL)
    for row in rows:
        _check(type(row) in (list, tuple) and 1 <= len(row) == len(rows[0]) <= 64)
        writer.writerow([_cell(s) for s in row])
        _check(out.tell() <= 512000)
    return out.getvalue().encode("utf8")


def _markdown(s):
    # Prevent headings, inline HTML and links supplied as data.
    plain = " ".join(s.splitlines()).strip()
    return re.sub(r"([\\!#*+_.>\[\]\x60~|()-])", r"\\\1", escape(plain, quote=False))


_STYLE = """
body{color:#17213a;background:#f1f4fb;margin:0;font:16px/1.55 system-ui,sans-serif}
main{max-width:55rem;background:white;margin:auto;padding:clamp(1rem,4vw,3rem);overflow-wrap:anywhere}
header{color:#5442af;font-weight:bold;letter-spacing:.13em;text-transform:uppercase;font-size:.8rem}
h1{font-size:clamp(1.6rem,5vw,2.25rem);line-height:1.15}h2{font-size:1.2rem;margin-top:2rem}
figure{margin:1.5rem 0;break-inside:avoid}img{width:100%;border-radius:.6rem}
section{overflow:auto}table{border-collapse:collapse;font-variant-numeric:tabular-nums;width:100%}
th,td{padding:.45rem .6rem;text-align:left;border-bottom:1px solid #d5dcee}
th{background:#edf0ff;color:#392c86}tr{break-inside:avoid}p,td{white-space:pre-wrap}
@media print{body,main{background:white;font-size:10pt;padding:0}section{overflow:visible}thead{display:table-header-group}}
"""


def _render(source, attachments):
    _check(type(source) is dict and set(source) == {"title", "lines"})
    title, lines = source["title"], source["lines"]
    _check(type(title) is str and title.strip() and len(title) <= 1024)
    _check(type(lines) is list and len(lines) <= 2000 and all(type(s) is str for s in lines))
    inspect_input(source)
    facts = canonical(source)
    _check(len(facts) <= 512000)
    md = ["# " + _markdown(title)] + [_markdown(s) for s in lines]
    html = [
        '<!doctype html><html lang="en"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        'style-src \'unsafe-inline\'; img-src data:; base-uri \'none\'; form-action \'none\'">',
        f'<title>{escape(title)}</title><style>{_STYLE}</style><main>',
        f'<header>Pocket to Infinity</header><h1>{escape(title)}</h1>',
        *(f"<p>{escape(line)}</p>" for line in lines)
    ]
    for name, raw in sorted(attachments.items()):
        _check(type(name) is str and type(raw) is bytes)
        label = name.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").capitalize()
        if name == "validator.py":
            from .local.validator_build import verified_source
            _check(verified_source(raw.decode("ascii")))
            md.append("The Python validator is included as validator.py.")
            html.append("<h2>Python source</h2><details><summary>View validator.py</summary><pre>"+escape(raw.decode("ascii"))+"</pre></details>")
        elif name.endswith(".svg"):
            _name(name, "svg")
            data = base64.b64encode(_svg(raw)).decode("ascii")
            md.append(f"![{label}]({name})")
            html.append(f'<figure><img alt="{label}" src="data:image/svg+xml;base64,{data}"></figure>')
        else:
            _name(name, "csv")
            _check(len(raw) <= 512000)
            rows = []
            for row in csv.reader(io.StringIO(raw.decode("utf8"), newline=""), strict=True):
                _check(len(rows) < 2001 and 1 <= len(row) <= 64)
                rows.append(row)
            _check(_csv(rows) == raw)
            md.append(f"[{label} (CSV)]({name})")
            html.append(f"<h2>{label}</h2><section><table><thead>")
            for i, row in enumerate(rows):
                tag = "td" if i else "th"
                html.append("<tr>" + "".join(f"<{tag}>{escape(s)}</{tag}>" for s in row) + "</tr>")
                if not i:
                    html.append("</thead><tbody>")
            html.append("</tbody></table></section>")
    html.append("</main></html>")
    files = {**attachments, "report.json": facts, "report.md": ("\n\n".join(md) + "\n").encode(),
             "report.html": "".join(html).encode()}
    _check(sum(map(len, files.values())) <= MAX_ZIP - 600000)
    return files


def build_files(title, lines, tables, charts, *, validator=None):
    """Create an inert report, portable data files and machine-readable facts in memory."""
    _check(type(tables) is dict and type(charts) is dict and len(tables) + len(charts) <= MAX_MEMBERS - 5)
    attachments = {}
    for key, rows in tables.items():
        _check(type(key) is str)
        name = _name(key if key.endswith(".csv") else key + ".csv", "csv")
        attachments[name] = _csv(rows)
    for key, chart in charts.items():
        attachments[_name(key, "svg")] = validate_chart(chart)
    _check(len({name.lower() for name in attachments}) == len(tables) + len(charts))
    if validator is not None:
        attachments["validator.py"] = validator.encode("ascii")
    return _render({"title": title, "lines": lines}, attachments)


def _hash_field(value):
    _check(type(value) is str and re.fullmatch("[a-f0-9]{64}", value))


def _check_receipt(receipt, files, lines):
    """Check task/report binding and the ordered dependency trace. No route is executed."""
    inspect_input(receipt)
    _check(canonical(receipt.get("artifacts")) == canonical(_inventory(files)))
    _hash_field(receipt.get("workflow_sha256"))
    _check(receipt.get("attempted") is True)
    for gate in ("trading_authorized", "paid_call_authorized", "production_write_authorized"):
        _check(receipt.get(gate) is False)

    status, issues = receipt.get("status"), receipt.get("issues")
    _check(status in ("TASK_EXECUTED", "TASK_PARTIAL"))
    _check(type(issues) is list and all(type(issue) is str and issue.strip() for issue in issues))
    _check(bool(issues) == (status == "TASK_PARTIAL"))
    _check(len(lines) > len(issues) + 1 and lines[:len(issues) + 1] == [status] + issues)
    summary = "\n".join(lines[1:])
    _check(receipt.get("summary") == (summary if len(summary) <= 2500 else
                                     summary[:2460] + "\nSee the complete report."))

    steps, records = receipt.get("steps"), receipt.get("receipts")
    _check(type(steps) is list and type(records) is list and 1 <= len(steps) == len(records) <= 16)
    previous = {}
    for step, record in zip(steps, records):
        _check(type(step) is dict and type(record) is dict)
        name, route = step.get("id"), step.get("route")
        _check(type(name) is str and re.fullmatch("[a-z][a-z0-9_]{0,63}", name) and name not in previous)
        _check(type(route) is str and route in ROUTES and step.get("kind") == "local_compute")
        _check(record.get("id") == name and record.get("route") == route)
        deps, inputs = step.get("depends_on"), step.get("inputs")
        _check(type(deps) is list and all(type(d) is str and d in previous for d in deps))
        _check(deps == sorted(set(deps)) and type(inputs) is dict)
        for spec in inputs.values():
            _check(type(spec) is dict and type(spec.get("type")) is str)
            if "from" in spec:
                _check(spec["from"] in deps and type(spec.get("field")) is str)
        state = record.get("status")
        _check(state in ("EXECUTED", "FAILED", "REFUSED", "SKIPPED"))
        _check(record.get("attempted") is (state in ("EXECUTED", "FAILED")))
        _check((state == "SKIPPED") == any(previous[d] != "EXECUTED" for d in deps))
        if state == "EXECUTED":
            _hash_field(record.get("input_sha256"))
            _hash_field(record.get("result_sha256"))
        else:
            _check(status == "TASK_PARTIAL" and "input_sha256" not in record and "result_sha256" not in record)
        previous[name] = state
    _check("EXECUTED" in previous.values())
    has_builder = any(r["route"]=="dev.check_validator" and r["status"]=="EXECUTED" for r in records)
    _check(("validator.py" in files) == has_builder)
    if has_builder:
        _check([r["route"] for r in records]==["dev.build_validator","dev.check_validator"])


def pack(files, receipt):
    """Canonical, reproducible ZIP. Fixed metadata and stored members avoid decompression risks."""
    _check(type(files) is dict and REPORTS <= files.keys() and len(files) <= MAX_MEMBERS - 2)
    _check(type(receipt) is dict and all(type(k) is str and type(v) is bytes for k, v in files.items()))
    _check(sum(map(len, files.values())) <= MAX_ZIP and len({n.lower() for n in files}) == len(files))
    source = load_json(files["report.json"])
    _check(_render(source, {k: v for k, v in files.items() if k not in REPORTS}) == files)
    _check_receipt(receipt, files, source["lines"])
    members = {**files, "receipt.json": canonical(receipt)}
    _check(len(members["receipt.json"]) <= 512000)
    members["manifest.json"] = canonical({"format": "pocket-task-v1", "files": _inventory(members)})
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", allowZip64=False) as archive:
        for name, raw in sorted(members.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    _check(out.tell() <= MAX_ZIP)
    return out.getvalue()


def verify(blob):
    """Never extract. Check bounds, paths, CRCs, digests, renderings and canonical ZIP structure."""
    try:
        _check(type(blob) is bytes and 22 <= len(blob) <= MAX_ZIP)
        # Bound the central directory before asking zipfile to allocate any member objects.
        sig, disk, start, here, count, size, offset, note = struct.unpack("<4s4H2IH", blob[-22:])
        _check(sig == b"PK\x05\x06" and disk == start == note == 0 and 5 <= here == count <= MAX_MEMBERS)
        _check(size <= 4096 and offset + size == len(blob) - 22 and blob[-42:-38] != b"PK\x06\x07")
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            entries = archive.infolist()
            _check(len(entries) == count and len({e.filename.lower() for e in entries}) == count)
            _check(sum(e.file_size for e in entries) <= MAX_ZIP)
            for e in entries:
                _check(e.orig_filename == e.filename and not e.flag_bits and not e.extra and
                       e.compress_type == zipfile.ZIP_STORED and e.compress_size == e.file_size)
                if e.filename not in REPORTS | {"receipt.json", "manifest.json", "validator.py"}:
                    _name(e.filename, "(?:csv|svg)")
                if e.filename.endswith(".json"):
                    _check(e.file_size <= 512000)
            members = {e.filename: archive.read(e) for e in entries}
        # Rebuilding also binds manifest.json to every byte of every other file.
        members.pop("manifest.json")
        receipt = load_json(members.pop("receipt.json"))
        _check(pack(members, receipt) == blob)
        return {"status": "VERIFIED", "sha256": _sha(blob), "files": sorted(members),
                "scope": "Bundle integrity and report consistency only."}
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError, IndexError,
            AttributeError, zipfile.BadZipFile, RuntimeError, OSError, EOFError, struct.error, csv.Error):
        return {"status": "INVALID", "reason": "Malformed, unsafe or changed task bundle."}
