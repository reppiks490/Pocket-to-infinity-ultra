#!/usr/bin/env python3
"""Offline Office interchange checks against a fresh extraction of pocket.zip.

Only the checker uses independent libraries. The bundled MCP runs in a
separate isolated Python process without site packages. All inputs are
synthetic. Evidence contains counts, package versions and hashes only.

Run python3 -I -B scripts/check-exchange.py with optional --archive and
--output paths. An unexpected refusal, missing route or discrepancy fails.
"""
import argparse
import base64
from collections import Counter
import csv
from datetime import date, datetime
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import zipfile

from docx import Document
from lxml import etree as xml
import openpyxl
from pptx import Presentation
import xlsxwriter

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build-galaxy"
VERIFY = runpy.run_path(str(ROOT / "portable" / "Verify.py"))
MAX_INPUT = 32768


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(obj):
    return sha(encode(obj))


def b64(raw):
    return base64.b64encode(raw).decode("ascii")


def save(doc):
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def artifact(result):
    raw = base64.b64decode(result["file"]["base64"], validate=True)
    require(len(raw) == result["bytes"] and sha(raw) == result["sha256"], "Artifact integrity mismatch")
    return raw


def extract(archive, root):
    raw = VERIFY["archive_snapshot"](archive)
    with zipfile.ZipFile(io.BytesIO(raw)) as package:
        entries = VERIFY["preflight_entries"](package.infolist())
        package.extractall(root, members=entries)
    verified = VERIFY["verify_dir"](root)
    return sha(raw), verified["manifest_sha256"]


def step(ident, route, **args):
    return dict(id=ident, route=route, arguments=args)


def ref(ident, path):
    return {"$ref": ident, "path": "/"+path}


def frame(ident):
    return dict(headers=ref(ident, "headers"), rows=ref(ident, "rows"))


class Exchange:
    def __init__(self):
        self.cases = []
        self.gaps = []
        self.libs = {pkg: importlib.metadata.version(pkg) for pkg in
                     ("openpyxl", "XlsxWriter", "python-docx", "python-pptx", "lxml")}

    def add(self, name, fmt, direction, reference, call, expected, observe, rows, source=None):
        request = dict(mode="execute", **call)
        self.cases.append((dict(case=name, format=fmt, direction=direction,
                                reference=reference, rows=rows), request, expected, observe, source))

    def export(self, name, fmt, reference, args, expected, read, rows):
        route = "doc."+fmt+"_create" if fmt != "csv" else "doc.delimited_file"
        self.add(name, fmt, "export", reference, dict(route=route, arguments=args),
                 expected, lambda result: read(artifact(result)), rows)

    def ingest(self, name, fmt, reference, raw, expected, read, rows, **opts):
        args = dict(data=b64(raw), **opts)
        self.add(name, fmt, "import", reference, dict(route="doc."+fmt+"_read", arguments=args),
                 expected, read, rows, raw)

    def default_template(self, name, fmt, reference, raw, expected, read, rows):
        # Exercise the real size refusal. If the native default ever becomes
        # small enough, require a successful import and compare its contents.
        if len(encode(dict(data=b64(raw)))) <= MAX_INPUT:
            self.ingest(name, fmt, reference, raw, expected, read, rows)
            return
        self.add(name, fmt, "limit", reference, dict(route="doc."+fmt+"_read", arguments={"data": b64(raw)}),
                 "32 KiB", None, 0, raw)
        self.gaps.append(dict(case=name, reason="Default template exceeds 32 KiB base64 JSON request",
                              file_bytes=len(raw), request_bytes=len(encode(dict(data=b64(raw))))))

    def dispatch(self, root):
        inventory = json.loads((root/"ROUTE-INVENTORY.json").read_bytes())["routes"]
        local = {r["route"] for r in inventory if r["kind"] == "local_compute"}
        messages = []
        for i, (case, request, *_rest) in enumerate(self.cases, 1):
            case["routes"] = [s["route"] for s in request.get("steps", [request])]
            require(set(case["routes"]) <= local, case["case"]+" requires missing or non-local routes")
            messages.append(encode(dict(jsonrpc="2.0", id=i, method="tools/call",
                                        params=dict(name="pocket_execute", arguments=request))))
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "LANG", "LC_ALL") if k in os.environ}
        proc = subprocess.run([sys.executable, "-I", "-S", "-B", str(root/"MCPLaunch.py")], cwd=root,
                              input=b"\n".join(messages)+b"\n", capture_output=True, env=env, timeout=90, check=True)
        answers = proc.stdout.splitlines()
        require(len(answers) == len(messages), "Unexpected number of MCP replies")
        for i, (line, entry) in enumerate(zip(answers, self.cases), 1):
            case, request, expected, observe, source = entry
            name = case["case"]
            reply = json.loads(line)
            require(reply.get("id") == i and "result" in reply, name+" missing MCP response")
            body = reply["result"]
            data = json.loads(body["content"][0]["text"])
            case["request_sha256"] = digest(request)
            if source is not None:
                case.update(source_sha256=sha(source), source_bytes=len(source))
            if case["direction"] == "limit":
                size = expected == "32 KiB"
                require(body.get("isError") and data["status"] == "REFUSED" and data["attempted"] != size
                        and expected in data.get("detail", ""), name+" expected refusal missing")
                case.update(status="EXPECTED_SIZE_REFUSAL" if size else "EXPECTED_PART_REFUSAL",
                            reason_sha256=digest(data["detail"]))
                continue
            require(not body.get("isError"), name+" failed with "+data.get("status", "MCP error"))
            if "steps" in request:
                require(data["status"] == "WORKFLOW_EXECUTED" and data["result_sha256"] == digest(data["steps"])
                        and data["workflow_sha256"] == digest(request["steps"]), name+" workflow integrity mismatch")
                receipts = [s["receipt"] for s in data["steps"]]
            else:
                require(data["input_sha256"] == digest(request["arguments"]), name+" input hash mismatch")
                receipts = [data]
            require([r["route"] for r in receipts] == case["routes"], name+" unexpected routes")
            for r in receipts:
                require(r["status"] == "EXECUTED" and r["attempted"] and r["route_kind"] == "local_compute"
                        and r["result_sha256"] == digest(r["result"]), name+" result integrity mismatch")
            case["result_sha256"] = [r["result_sha256"] for r in receipts]
            result = receipts[-1]["result"]
            if "file" in result:
                raw = artifact(result)
                case.update(artifact_sha256=sha(raw), artifact_bytes=len(raw))
            observed = observe(result)
            case.update(observed_sha256=digest(observed), expected_sha256=digest(expected))
            require(case["observed_sha256"] == case["expected_sha256"], name+" independent comparison failed")
            case["status"] = "MATCH"

    def report(self, archive_sha256, manifest_sha256):
        rows = [entry[0] for entry in self.cases]
        matched = [r for r in rows if r["status"] == "MATCH"]
        require(len({r["case"] for r in rows}) == len(rows), "Duplicate exchange case")
        summary = dict(cases=len(rows), matched=len(matched),
                       expected_size_refusals=sum(r["status"] == "EXPECTED_SIZE_REFUSAL" for r in rows),
                       expected_part_refusals=sum(r["status"] == "EXPECTED_PART_REFUSAL" for r in rows),
                       by_direction=dict(Counter(r["direction"] for r in matched)),
                       by_format=dict(Counter(r["format"] for r in matched)),
                       local_executions=sum(len(r["routes"]) for r in matched),
                       unique_routes=len({name for r in matched for name in r["routes"]}),
                       checked_rows=sum(r["rows"] for r in matched), public_calls=0)
        return dict(archive_sha256=archive_sha256, manifest_sha256=manifest_sha256,
                    python=sys.version.split()[0], libraries=self.libs, summary=summary,
                    scope="Synthetic interchange samples. Rows count data rows, paragraphs, slides or PDF body lines. "
                          "OpenDocument checks cover ZIP metadata and selected XML content with lxml. "
                          "No layout fidelity or full document standard conformance claim.",
                    gaps=self.gaps, cases=rows)


def excel(raw):
    book = openpyxl.load_workbook(io.BytesIO(raw), data_only=False)
    try:
        sheet = book.active
        cells = [list(row) for row in sheet.iter_rows(values_only=True)]
        require(not any(cell.data_type == "f" for row in sheet for cell in row), "Unexpected Excel formula")
        require(sheet.freeze_panes == "A2" and sheet.auto_filter.ref == sheet.dimensions, "Lost Excel filter/freeze")
        return [sheet.title, cells]
    finally:
        book.close()


def deck(raw):
    slides = Presentation(io.BytesIO(raw)).slides
    table, = [s.table for s in slides[1].shapes if s.has_table]
    chart, = [s.chart for s in slides[2].shapes if s.has_chart]
    embedded = openpyxl.load_workbook(io.BytesIO(chart.part.chart_workbook.xlsx_part.blob))
    try:
        return dict(titles=[s.shapes.title.text for s in slides],
                    table=[[cell.text for cell in row.cells] for row in table.rows],
                    notes=slides[2].notes_slide.notes_text_frame.text,
                    categories=[c.label for c in chart.plots[0].categories],
                    series=[[s.name, list(s.values)] for s in chart.series],
                    workbook=[list(row) for row in embedded.active.values])
    finally:
        embedded.close()


def exports(exchange):
    headers = ["Code", "Qty", "Posted", "Note"]
    rows = [["007", -1.25, False, "=2+2"], ["020", 0, True, "北 & λ"], ["001", None, False, "'keep"]]
    exchange.export("excel_literals", "xlsx", "openpyxl", dict(headers=headers, rows=rows, sheet="Tide log"),
                    ["Tide log", [headers, *rows]], excel, len(rows))
    lines = ["Bay & marsh", "Jo", "One\tTwo\nThree", "High tide · 東京"]
    exchange.export("word_paragraphs", "docx", "python-docx",
                    dict(title=lines[0], author=lines[1], paragraphs=lines[2:]), lines,
                    lambda raw: [p.text for p in Document(io.BytesIO(raw)).paragraphs], len(lines))
    chart = dict(headers=["Week", "Bay", "Hill"], rows=[["W1", 8, 11], ["W2", 14, 9]])
    args = dict(title="Field trial", slides=[
        dict(title="Raw data", layout="table", **chart),
        dict(title="Counts", layout="line", notes="Two sites\nFour counts", **chart)])
    expected = dict(titles=["Field trial", "Raw data", "Counts"], notes="Two sites\nFour counts",
                    table=[["Week", "Bay", "Hill"], ["W1", "8", "11"], ["W2", "14", "9"]],
                    categories=["W1", "W2"], series=[["Bay", [8.0, 14.0]], ["Hill", [11.0, 9.0]]],
                    workbook=[chart["headers"], *chart["rows"]])
    exchange.export("powerpoint_embedded_chart", "pptx", "python-pptx + openpyxl", args, expected, deck, 3)
    exchange.export("csv_quoted_literals", "csv", "stdlib csv",
                    dict(headers=["Code", "Note", "Delta"], rows=[["007", "=1+1", -2], ["042", 'A, "line"\nB', 3]],
                         bom=True),
                    [["Code", "Note", "Delta"], ["007", "'=1+1", "-2"], ["042", 'A, "line"\nB', "3"]],
                    lambda raw: list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""))), 2)
    try:
        exchange.libs["PyMuPDF"] = importlib.metadata.version("PyMuPDF")
    except importlib.metadata.PackageNotFoundError:
        exchange.gaps.append(dict(case="pdf_pages", reason="PyMuPDF unavailable"))
        return
    import pymupdf

    def pdf(raw):
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            require(not doc.is_repaired, "PDF needed repairs")
            for page in doc:
                require(min(page.get_pixmap().samples) < 128, "Blank PDF page")
            return [p.get_text().splitlines() for p in doc]

    title = "Café & coast"
    lines = [f"Observation {i:02d} (£2.50)" for i in range(1, 48)]
    exchange.export("pdf_pages", "pdf", "PyMuPDF", dict(title=title, paragraphs=["\n".join(lines)]),
                    [[title, *lines[:43], "Page 1 of 2"], [title, *lines[43:], "Page 2 of 2"]], pdf, len(lines))


def office_imports(exchange):
    # Public producer APIs generate both a stock-template file and a compact
    # fixture. Verify compact files in the producer before handing off to MCP.
    doc = Document()
    doc.add_heading("Night log", 1)
    p = doc.add_paragraph()
    p.add_run("East").bold = True
    p.add_run(" & West\nA\tB")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text, table.cell(0, 1).text = "007", "船"
    target = ["Night log", "East & West\nA\tB", "007", "船"]

    def words(result):
        return result["paragraphs"]

    exchange.default_template("word_default", "docx", "python-docx", save(doc), target, words, len(target))
    for key, rel in list(doc.part.rels.items()):
        if rel.reltype.rsplit("/", 1)[-1] in ("stylesWithEffects", "numbering", "customXml"):
            doc.part.drop_rel(key)
    for style in list(doc.styles):
        if style.name not in ("Normal", "Heading 1", "Normal Table", "Default Paragraph Font"):
            style.delete()
    raw = save(doc)
    reopened = Document(io.BytesIO(raw))
    require([p.text for p in reopened.paragraphs]+[c.text for c in reopened.tables[0].rows[0].cells] == target,
            "Compact Word fixture changed")
    exchange.ingest("word_compact_styles", "docx", "python-docx with reduced styles", raw, target, words, len(target))

    ppt = Presentation()
    captions = [["Harbour", "East & West"], ["Safety", "Tide at 08:00"]]
    for title, subtitle in captions:
        slide = ppt.slides.add_slide(ppt.slide_layouts[0])
        slide.shapes.title.text = title
        slide.placeholders[1].text = subtitle
    target = [captions, ["", ""]]

    def pages(result):
        return [[s["paragraphs"] for s in result["slides"]], [s["notes"] for s in result["slides"]]]

    exchange.default_template("slides_default", "pptx", "python-pptx", save(ppt), target, pages, 2)
    for layout in list(ppt.slide_layouts):
        if not layout.used_by_slides:
            ppt.slide_layouts.remove(layout)
    ppt.slides[1].notes_slide.notes_text_frame.text = "Bring maps"
    for key, rel in list(ppt.part.rels.items()):
        if rel.reltype.endswith("/printerSettings"):
            raw = save(ppt)
            if len(encode(dict(data=b64(raw)))) <= MAX_INPUT:
                exchange.add("slides_printer_settings", "pptx", "limit", "python-pptx",
                             dict(route="doc.pptx_read", arguments=dict(data=b64(raw))),
                             "Unsupported package part", None, 0, raw)
                exchange.gaps.append(dict(case="slides_printer_settings",
                                          reason="Unsupported binary printer settings", file_bytes=len(raw)))
            ppt.part.drop_rel(key)
    raw = save(ppt)
    reopened = Presentation(io.BytesIO(raw))
    require([[s.shapes.title.text, s.placeholders[1].text] for s in reopened.slides] == captions,
            "Compact PowerPoint fixture changed")
    exchange.ingest("slides_compact_master", "pptx", "python-pptx without unused layouts and printer settings", raw,
                    [captions, ["", "Bring maps"]], pages, 2)

    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Samples"
    names = ["ID", "Active", "Date", "Notes", "Total"]
    sheet.append(names)
    sheet.append(["007", False, date(2024, 2, 29), "=literal", "=1+2"])
    sheet["D2"].data_type = "s"
    sheet["A4"], sheet["D4"] = "008", "北 & Ω"
    raw = save(book)
    book.close()
    expected = dict(headers=names, rows=[["007", False, 45351, "=literal", None], [None]*5,
                                        ["008", None, None, "北 & Ω", None]], literal="'=literal",
                    expression="=1+2", uncached=1)
    exchange.ingest("excel_sparse_dates", "xlsx", "openpyxl", raw, expected,
                    lambda r: dict(headers=r["headers"], rows=r["rows"], literal=r["cells"]["D2"],
                                   expression=r["cells"]["E2"], uncached=r["uncached_count"]), 3,
                    formulas=True)


_OD = "urn:oasis:names:tc:opendocument:xmlns:"
_NS = {k: _OD+k+":1.0" for k in ("office", "text", "table", "manifest")}


def od_fixture(kind, body):
    # A separate producer using literal ODF 1.2 parts and stored ZIP entries.
    # It neither calls the Pocket writers nor modifies their files.
    mime = "application/vnd.oasis.opendocument."+kind
    manifest = f"""<manifest:manifest xmlns:manifest="{_NS['manifest']}" manifest:version="1.2">
    <manifest:file-entry manifest:full-path="/" manifest:media-type="{mime}"/>
    <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
    </manifest:manifest>"""
    content = f"""<office:document-content xmlns:office="{_NS['office']}" xmlns:text="{_NS['text']}"
        xmlns:table="{_NS['table']}" xmlns:of="{_OD}of:1.2" office:version="1.2">
        <office:body><office:{kind}>{body}</office:{kind}></office:body></office:document-content>"""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for key, text in (("mimetype", mime), ("META-INF/manifest.xml", manifest), ("content.xml", content)):
            data = text.encode()
            if key.endswith(".xml"):
                data = xml.tostring(xml.fromstring(data), xml_declaration=True, encoding="UTF-8")
            z.writestr(zipfile.ZipInfo(key), data)
    return out.getvalue()


def od_body(raw, kind):
    parser = xml.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    mime = "application/vnd.oasis.opendocument."+kind
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        first = z.infolist()[0]
        require(z.testzip() is None and first.filename == "mimetype" and first.compress_type == zipfile.ZIP_STORED
                and z.read(first).decode() == mime, "Invalid OpenDocument container")
        manifest = xml.fromstring(z.read("META-INF/manifest.xml"), parser)
        paths = {x.get("{"+_NS["manifest"]+"}full-path"): x.get("{"+_NS["manifest"]+"}media-type")
                 for x in manifest.xpath("manifest:file-entry", namespaces=_NS)}
        require(paths["/"] == mime and paths["content.xml"] == "text/xml", "OpenDocument manifest mismatch")
        root = xml.fromstring(z.read("content.xml"), parser)
        body, = root.xpath("office:body/office:"+kind, namespaces=_NS)
        return body


def opendocument(exchange):
    raw = od_fixture("text", """
        <text:h text:outline-level="1">Survey</text:h>
        <text:p>East<text:s text:c="3"/><text:span>Bay</text:span><text:tab/>009<text:line-break/>Done.</text:p>""")
    exchange.ingest("odt_inline_markup", "odt", "independent ODF 1.2 XML fixture", raw,
                    [["Survey"], ["Survey", "East   Bay\t009\nDone."]], lambda r: [r["headings"], r["paragraphs"]], 2)
    raw = od_fixture("spreadsheet", """
        <table:table table:name="Log"><table:table-column table:number-columns-repeated="4"/>
        <table:table-header-rows><table:table-row>
        <table:table-cell office:value-type="string"><text:p>ID</text:p></table:table-cell>
        <table:table-cell office:value-type="string"><text:p>Day</text:p></table:table-cell>
        <table:table-cell office:value-type="string"><text:p>Ready</text:p></table:table-cell>
        <table:table-cell office:value-type="string"><text:p>Units</text:p></table:table-cell>
        </table:table-row></table:table-header-rows>
        <table:table-row table:number-rows-repeated="2">
        <table:table-cell office:value-type="string" office:string-value="009"/>
        <table:table-cell office:value-type="date" office:date-value="2026-10-31"/>
        <table:table-cell office:value-type="boolean" office:boolean-value="false"/>
        <table:table-cell table:formula="of:=3+2" office:value-type="float" office:value="5"/>
        </table:table-row></table:table>""")
    exchange.ingest("ods_typed_repeat", "ods", "independent ODF 1.2 XML fixture", raw,
                    [["ID", "Day", "Ready", "Units"], [["009", "2026-10-31", False, 5]]*2, 2],
                    lambda r: [r["headers"], r["rows"], r["formula_count"]], 2)

    def text(raw):
        body = od_body(raw, "text")
        return [[xml.QName(t).localname, t.xpath("string(.)")] for t in body]

    def table(raw):
        root = od_body(raw, "spreadsheet")
        records = []
        for row in root.xpath("table:table/table:table-row", namespaces=_NS):
            cells = []
            for cell in row.xpath("table:table-cell", namespaces=_NS):
                kind = cell.xpath("string(@office:value-type)", namespaces=_NS)
                attr = {"float": "@office:value", "boolean": "@office:boolean-value"}.get(kind, "text:p")
                cells.append([kind, cell.xpath("string("+attr+")", namespaces=_NS)])
            records.append(cells)
        return records

    exchange.export("odt_heading_and_body", "odt", "lxml + zipfile",
                    {"sections": {"Results": "East & West\n北"}}, [["h", "Results"], ["p", "East & West"], ["p", "北"]],
                    text, 3)
    exchange.export("ods_numeric_and_text", "ods", "lxml + zipfile",
                    dict(headers=["ID", "Units", "Ready"], rows=[["007", -2.5, False], ["=1+2", 3, True]]),
                    [[["string", "ID"], ["string", "Units"], ["string", "Ready"]],
                     [["string", "007"], ["float", "-2.5"], ["boolean", "false"]],
                     [["string", "=1+2"], ["float", "3"], ["boolean", "true"]]], table, 2)


def transformations(exchange):
    import pandas as pd
    exchange.libs["pandas"] = pd.__version__

    # A native shared-string workbook with two sheets. The cached result is
    # deliberately stale so executing the formula would fail the comparison.
    buf = io.BytesIO()
    headers = ["Code", "Period", "Qty", "Posted"]
    rows = [["007", "Jan", "3", True], ["010", "Feb", "5", True], ["001", "Jan", "09", True],
            ["007", "Jan", "4", True], ["010", "Jan", "2", False], ["007", "Feb", "5", True],
            ["010", "Jan", "-5", True]]
    with xlsxwriter.Workbook(buf, {"in_memory": True}) as book:
        book.set_properties({"created": datetime(2025, 1, 1)})
        meta = book.add_worksheet("Overview")
        meta.write_row(0, 0, ["Name", "Units", "Total", "Literal"])
        meta.write_rich_string("A2", "East ", book.add_format({"bold": True}), "Bay")
        meta.write_number("B2", 8)
        meta.write_formula("C2", "=B2*3", None, 19)
        meta.write_string("D2", "=3+4")
        sales = book.add_worksheet("Ledger")
        sales.write_row(0, 0, headers)
        for n, row in enumerate(rows, 1):
            sales.write_row(n, 0, row)
    raw = buf.getvalue()
    for forward in (False, True):
        name = "excel_formula_text" if forward else "excel_stored_cache"
        exchange.ingest(name, "xlsx", "XlsxWriter", raw,
                        [["Overview", "Ledger"], [["East Bay", 8, 19, "=3+4"]], "=B2*3" if forward else 19, "'=3+4"],
                        lambda r: [r["sheets"], r["rows"], r["cells"]["C2"], r["cells"]["D2"]], 1,
                        formulas=forward)

    lookup = [["007", "North"], ["001", "North"], ["010", "South"]]
    steps = [
        step("load", "doc.xlsx_read", data=b64(raw), sheet="Ledger"),
        step("typed", "table.normalize", **frame("load"), types={"Qty": "integer"}),
        step("qc", "table.quality", **frame("typed"), rules={"Qty": {"type": "integer", "min": 1}}),
        step("active", "table.query", headers=ref("qc", "clean_headers"), rows=ref("qc", "clean_rows"),
             where=[["Posted", "eq", True]], order=[["Code", "asc"], ["Period", "desc"]]),
        step("region", "table.join", **frame("active"), right_headers=["Code", "Region"],
             right_rows=lookup, keys=["Code"], cardinality="many_to_one"),
        step("summary", "table.pivot", **frame("region"), index=["Region"], column="Period",
             value="Qty", fill_zero=True),
        step("export", "doc.xlsx_create", **frame("summary"), sheet="Regional units")]
    df = pd.DataFrame(rows, columns=headers)
    df["Qty"] = pd.to_numeric(df["Qty"])
    valid = df.loc[df.Posted & (df.Qty >= 1)].sort_values(["Code", "Period"], ascending=[True, False])
    combined = valid.merge(pd.DataFrame(lookup, columns=["Code", "Region"]), on="Code", validate="many_to_one")
    pivot = combined.pivot_table(values="Qty", index="Region", columns="Period", aggfunc="sum", sort=False,
                                 fill_value=0).reset_index()
    expected = [pivot.columns.tolist(), *pivot.values.tolist()]
    require(expected == [["Region", "Jan", "Feb"], ["North", 16, 5], ["South", 0, 5]], "Ledger oracle changed")
    exchange.add("ledger_to_regional_pivot", "xlsx", "transform", "XlsxWriter + pandas + openpyxl",
                 dict(steps=steps), ["Regional units", expected],
                 lambda result: excel(artifact(result)), len(pivot), raw)

    # Merge complementary missing values, stack the months and compare with a
    # different statement. Compute the reference by a wide-column sum and an
    # outer merge instead of following the portable transformation algorithm.
    wide = [["007", 2, 4], ["003", 3, None], ["003", None, 6], ["009", 4, 5]]
    cols = ["ID", "Jan", "Feb"]
    statement = [["007", 6], ["003", 10], ["004", 7]]
    book = openpyxl.Workbook()
    for row in [cols, *wide]:
        book.active.append(row)
    raw = save(book)
    book.close()
    steps = [
        step("load", "doc.xlsx_read", data=b64(raw)),
        step("collapse", "table.deduplicate", **frame("load"), keys=["ID"], keep="merge"),
        step("months", "table.unpivot", **frame("collapse"), index=["ID"], variable="Month", value="Qty"),
        step("sum", "table.summarize", **frame("months"), group=["ID"], measures=[["Qty", "sum", "Count"]]),
        step("compare", "table.reconcile", **frame("sum"), keys=["ID"], right_headers=["ID", "Count"],
             right_rows=statement),
        step("export", "doc.xlsx_create", **frame("compare"), sheet="Variances")]
    left = pd.DataFrame(wide, columns=cols).groupby("ID", sort=False).first().sum(axis=1)
    right = pd.DataFrame(statement, columns=["ID", "Count"]).set_index("ID")["Count"]
    comparison = pd.concat([left, right], axis=1)
    expected = [["ID", "status", "field", "left", "right", "delta"]]
    for code, (old, new) in comparison.iterrows():
        if old == new:
            continue
        status = "right_only" if pd.isna(old) else "left_only" if pd.isna(new) else "changed"
        expected.append([code, status, "Count", None if pd.isna(old) else int(old),
                         None if pd.isna(new) else int(new), int(new-old) if status == "changed" else None])
    require([r[0] for r in expected[1:]] == ["003", "009", "004"], "Statement oracle changed")
    exchange.add("monthly_statement_variances", "xlsx", "transform", "openpyxl + pandas",
                 dict(steps=steps), ["Variances", expected],
                 lambda result: excel(artifact(result)), len(expected)-1, raw)


def check(archive, output):
    exchange = Exchange()
    with tempfile.TemporaryDirectory(prefix="Pocket exchange ") as folder:
        root = Path(folder)
        pin, manifest = extract(archive, root)
        exports(exchange)
        office_imports(exchange)
        opendocument(exchange)
        transformations(exchange)
        exchange.dispatch(root)
        VERIFY["verify_dir"](root, manifest)
    report = exchange.report(pin, manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, sort_keys=True, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=BUILD/"pocket.zip")
    parser.add_argument("--output", type=Path, default=BUILD/"evidence"/"exchange.json")
    options = parser.parse_args()
    check(options.archive, options.output)
