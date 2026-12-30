#!/usr/bin/env python3
"""Check local pack plans, CLI exports, malformed inputs and reproducibility.

Use --archive for a trusted portable build. This runner validates that package
before executing it. Each invocation starts a clean Python interpreter without
site packages. Only synthetic data, portable artifacts and hashes enter evidence.
"""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build-galaxy"
VERIFY = runpy.run_path(str(ROOT / "portable" / "Verify.py"))
decode = VERIFY["decode"]
need = VERIFY["req"]
digest = VERIFY["digest"]

HEADERS = ["Park", "Units", "Code"]
ROWS = [["Marsh", "10", "001"], ["Orchard", "20", "002"], ["Orchard", "20", "002"],
        ["North", "30", "003"], ["Cliff", "40", "004"]]
CSV = ("\n".join(",".join(row) for row in [HEADERS, *ROWS]) + "\n").encode()
ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Pocket//Schedule//EN
BEGIN:VEVENT
UID:a
DTSTART:20260402T080000Z
DTEND:20260402T090000Z
SUMMARY:Field visit
END:VEVENT
BEGIN:VEVENT
UID:b
DTSTART:20260402T084500Z
DURATION:PT30M
SUMMARY:Debrief
END:VEVENT
END:VCALENDAR
""".replace(b"\n", b"\r\n")
GPX = b"""<gpx xmlns="http://www.topografix.com/GPX/1/1" version="1.1" creator="Pocket">
<trk><trkseg>
<trkpt lat="0" lon="0"><ele>36</ele><time>2026-04-02T08:00:00Z</time></trkpt>
<trkpt lat="0" lon="0.001"><ele>46</ele><time>2026-04-02T08:01:00Z</time></trkpt>
<trkpt lat="0" lon="0.002"><ele>42</ele><time>2026-04-02T08:07:00Z</time></trkpt>
</trkseg></trk></gpx>"""
PIXELS = [["#183550", "#FCBC30", "#183550"], ["#FCBC30", "#FCBC30", "#FCBC30"]]
READERS = {"md":"manuscript.read", "srt":"caption.srt_read", "project":"timeline.read", "cashbook":"cashbook.read"}
KINDS = {"csv": "analysis", "xlsx": "analysis", "ods": "analysis",
         "gpx": "trip", "ics": "agenda", "png": "image",
         "md": "book", "cashbook": "cashbook", "project": "project", "srt": "captions"}
STEP_FILES = {
    "analysis": {"profile": "profile.json", "exceptions": "exceptions.json", "report": "report.html",
                 "excel": "values.xlsx"},
    "trip": {"stats": "summary.json", "quality": "quality.json", "geojson": "track.geojson",
             "map_svg": "map.svg"},
    "agenda": {"conflicts": "conflicts.json", "resolve": "selection.json", "workload": "workload.json",
               "print": "agenda.html"},
    "image": {"indexed": "indexed.png", "trace": "trace.svg", "image": "sampled-colors.json"},
    "book": {"reader":"reader.html", "docx":"book.docx", "epub":"book.epub", "review":"review.json",
             "brief":"brief.json","index":"index.json"},
    "cashbook": {"report":"cashbook.html", "monthly":"monthly.json", "categories":"categories.json",
                 "recurring":"recurring.json", "duplicates":"duplicates.json", "refunds":"refunds.json", "excel":"ledger.xlsx"},
    "project": {"board":"board.html","gantt":"gantt.svg","calendar":"schedule.ics","workload":"workload.json",
                "schedule":"schedule.json","excel":"schedule.xlsx"},
    "captions": {"reader":"captions.html","webvtt":"track.vtt","transcript_doc":"transcript.docx",
                 "audit":"issues.json","coverage":"coverage.json","speakers":"speakers.json"}
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def png():
    """An RGB PNG with two exact colors, built independently from the decoder."""
    def chunk(name, raw):
        return struct.pack(">I", len(raw)) + name + raw + struct.pack(">I", zlib.crc32(name + raw))

    data = b"".join(b"\x00" + bytes.fromhex("".join(v[1:] for v in row)) for row in PIXELS)
    header = struct.pack(">2I5B", 3, 2, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(data)) + chunk(b"IEND", b""))


def check_indexed(data):
    need(data.startswith(b"\x89PNG\r\n\x1a\n"), "Indexed PNG signature")
    cursor, chunks = 8, {}
    while cursor < len(data):
        n, tag = struct.unpack_from(">I4s", data, cursor)
        raw = data[cursor+8:cursor+8+n]
        need(tag not in chunks and zlib.crc32(tag+raw) == struct.unpack_from(">I", data, cursor+8+n)[0],
             "Indexed PNG chunk integrity")
        chunks[tag] = raw
        cursor += 12+n
    need(struct.unpack(">2I5B", chunks[b"IHDR"]) == (3, 2, 8, 3, 0, 0, 0)
         and chunks[b"IEND"] == b"", "Indexed PNG format")
    palette = chunks[b"PLTE"]
    pixels = zlib.decompress(chunks[b"IDAT"])
    need(len(pixels) == 8 and pixels[::4] == bytes(2), "Indexed PNG scanlines")
    for i, row in enumerate(PIXELS):
        colors = [palette[3*x:3*x+3] for x in pixels[i*4+1:i*4+4]]
        need(colors == [bytes.fromhex(v[1:]) for v in row], "Pixel color changed")


def contents(files, kind):
    def svg(name):
        root = ET.fromstring(files[name])
        need(root.tag == "{http://www.w3.org/2000/svg}svg" and
             any(n.tag.endswith(("}path", "}polyline")) for n in root.iter()), "Empty SVG")

    def html(name):
        page = files[name].decode()
        need(page.lower().startswith("<!doctype html>") and "default-src 'none'" in page, "HTML document")
        return page

    if kind == "analysis":
        profile = decode(files["profile.json"])
        issues = decode(files["exceptions.json"])
        need((profile["row_count"], profile["repeated_rows"], profile["fields"][1]["median"]) == (5, 1, 20)
             and profile["fields"][2]["kind"] == "identifier", "Data analysis")
        need(issues["rows"] == [ROWS[2]] and issues["issues"][0]["duplicate_of"] == 2, "Exception records")
        need("Orchard" in html("report.html"), "Missing analysis source")
        with zipfile.ZipFile(io.BytesIO(files["values.xlsx"])) as wb:
            need(not wb.testzip(), "Spreadsheet CRC")
            data = ET.fromstring(wb.read("xl/worksheets/sheet1.xml"))
            rows = [["".join(c.itertext()) for c in row] for row in data.findall(".//{*}row")]
            need(rows == [HEADERS, *ROWS], "Spreadsheet values, order or leading zeroes changed")
    elif kind == "trip":
        stats = decode(files["summary.json"])
        need(stats["points"] == 3 and stats["elapsed_s"] == 420 and stats["ascent_m"] == 10
             and stats["descent_m"] == 4 and 222 < stats["distance_m"] < 223, "Track metrics")
        need(decode(files["quality.json"])["flags"] == [{"segment": 1, "point": 3, "issues": ["gap"]}],
             "GPS gap missing")
        geo = decode(files["track.geojson"])
        need(geo["type"] == "FeatureCollection" and geo["features"][0]["geometry"] ==
             {"type": "LineString", "coordinates": [[0, 0], [0.001, 0], [0.002, 0]]}, "GeoJSON points")
        svg("map.svg")
    elif kind == "agenda":
        need(decode(files["conflicts.json"])["overlap_seconds"] == 900, "Conflict duration")
        need(decode(files["workload.json"])["busy_seconds"] == 4500, "Calendar time union")
        need(len(decode(files["selection.json"])["kept"]) == 1, "Calendar selection")
        need("Field visit" in html("agenda.html"), "Agenda title")
    elif kind == "image":
        need(decode(files["sampled-colors.json"])["colors"] == PIXELS, "Sampled colors")
        check_indexed(files["indexed.png"])
        svg("trace.svg")
    elif kind in ("book", "captions"):
        book = kind == "book"
        phrase = "A field guide to night" if book else "Let us begin."
        need(phrase in html("reader.html" if book else "captions.html"), "Document preview")
        with zipfile.ZipFile(io.BytesIO(files["book.docx" if book else "transcript.docx"])) as doc:
            need(not doc.testzip() and phrase in "".join(ET.fromstring(doc.read("word/document.xml")).itertext()),
                 "Word text")
        if book:
            with zipfile.ZipFile(io.BytesIO(files["book.epub"])) as epub:
                need(epub.namelist()[0] == "mimetype" and epub.read("mimetype") == b"application/epub+zip"
                     and not epub.testzip() and any(phrase in "".join(ET.fromstring(epub.read(n)).itertext())
                     for n in epub.namelist() if n.endswith(".xhtml")), "EPUB text")
        else:
            track = files["track.vtt"].decode()
            need(track.startswith("WEBVTT") and "00:00:02.100 --> 00:00:03.500" in track and phrase in track,
                 "Subtitle timings or text")
    elif kind in ("project", "cashbook"):
        project = kind == "project"
        phrase = "Survey the coastline" if project else "Northstar"
        need(phrase in html("board.html" if project else "cashbook.html"), "Report content")
        with zipfile.ZipFile(io.BytesIO(files["schedule.xlsx" if project else "ledger.xlsx"])) as wb:
            need(not wb.testzip() and phrase in "".join(ET.fromstring(wb.read("xl/worksheets/sheet1.xml")).itertext()),
                 "Workbook source text")
        if project:
            need(phrase in "".join(ET.fromstring(files["gantt.svg"]).itertext()), "Gantt task")
            dates = files["schedule.ics"].decode()
            need("20260406" in dates and dates.count("BEGIN:VEVENT") == 5 and phrase in dates, "Schedule dates")
        else:
            need("120000" in files["monthly.json"].decode() and "Groceries" in files["categories.json"].decode(),
                 "Ledger cents and categories")
    else:
        raise AssertionError("Missing pack content checks for "+kind)


def validate(fmt, plan, result, raw, local):
    kind = KINDS[fmt]
    outputs = STEP_FILES[kind].copy()
    if fmt in ("ods", "xlsx"):
        outputs["export"] = outputs.pop("excel")
    spec = {"name": "Pocket-" + kind.title() + ".zip", "outputs": outputs}
    need(plan["bundle"] == result["bundle"] == spec, "Unexpected bundle")
    workflow = plan["workflow_sha256"]
    review = digest({"workflow": workflow, "bundle": spec})
    need(result["workflow_sha256"] == workflow and result["review_sha256"] == plan["review_sha256"] == review,
         "Plan identity changed")
    file = result["artifact"]["file"]
    need(file["file"]["mime"] == "application/zip" and file["file"]["name"] == spec["name"]
         and base64.b64decode(file["file"]["base64"], validate=True) == raw
         and file["sha256"] == sha(raw) and file["bytes"] == len(raw), "Artifact identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        VERIFY["preflight_entries"](archive.infolist())
        need(set(archive.namelist()) == {*outputs.values(), "manifest.json", "SHA256SUMS.txt"}, "Pack members")
        files = {name: archive.read(name) for name in archive.namelist()}
    checksums = files.pop("SHA256SUMS.txt")
    need(checksums == "".join(sha(b)+"  "+n+"\n" for n,b in sorted(files.items())).encode(), "Member SHA-256")
    manifest = decode(files.pop("manifest.json"))
    entries = manifest["files"]
    need(entries == file["members"] and len(entries) == len(outputs)
         and {e["step"]: e["name"] for e in entries} == outputs, "Step output mapping")
    receipts = {r["id"]: r for r in result["receipts"]}
    ids = [s["id"] for s in plan["steps"]]
    need(result["steps"] == plan["steps"], "Changed plan steps")
    need(len(receipts) == len(result["receipts"]) == len(set(ids)) == len(ids) and set(ids) == receipts.keys(),
         "Missing or duplicate receipts")
    steps = []
    for s in plan["steps"]:
        r = receipts[s["id"]]
        need(r["status"] == "EXECUTED" and r["attempted"] and r["hash_verified"] and
             r["route"] == s["route"] and s["kind"] == "local_compute" and s["route"] in local,
             "Unverified route")
        need(VERIFY["ishash"](r["input_sha256"]) and VERIFY["ishash"](r["result_sha256"]), "Digest format")
        if "result" in r:
            need(digest(r["result"]) == r["result_sha256"], "Embedded result digest")
        steps.append({k: r[k] for k in ("id", "route", "input_sha256", "result_sha256")})
    need(manifest == dict(schema="pocket.delivery/1", workflow_sha256=workflow, review_sha256=review,
                          steps=steps, files=entries), "Manifest receipt lineage")
    for entry in entries:
        name = entry["name"]
        b = files[name]
        need(entry["bytes"] == len(b) and entry["sha256"] == sha(b), "File digest")
        receipt = receipts[entry["step"]]
        if name.endswith(".json"):
            need(digest(decode(b)) == receipt["result_sha256"], "JSON result differs from verified step")
        elif "result" in receipt:
            need(base64.b64decode(receipt["result"]["file"]["base64"], validate=True) == b,
                 "File differs from verified step")
    contents(files, kind)
    return manifest


def check(archive, output):
    snapshot = VERIFY["archive_snapshot"](archive)
    report = dict(format="pocket-local-packs-1", archive_sha256=sha(snapshot), cases=[], refusals=[])
    samples = {}
    with tempfile.TemporaryDirectory(prefix="Pocket packs ") as temp:
        tmp = Path(temp)
        root = tmp / "portable"
        with zipfile.ZipFile(io.BytesIO(snapshot)) as z:
            z.extractall(root, members=VERIFY["preflight_entries"](z.infolist()))
        pin = VERIFY["verify_dir"](root)["manifest_sha256"]
        inventory = decode((root/"ROUTE-INVENTORY.json").read_bytes())["routes"]
        local = {row["route"] for row in inventory if row["kind"] == "local_compute"}

        def cli(*args, data=b"", fail=False):
            proc = subprocess.run([sys.executable, "-I", "-S", "-B", str(root/"Pocket.py"), *args],
                                  cwd=tmp, input=data, capture_output=True, timeout=30,
                                  env={k: os.environ[k] for k in ("PATH","LANG","SYSTEMROOT","WINDIR") if k in os.environ})
            need(proc.returncode == int(fail), f"Unexpected CLI return code {proc.returncode} for {args}")
            response = decode(proc.stdout)
            need(all(s["kind"] == "local_compute" and s["route"] in local
                     for s in response.get("steps", [])), "Unexpected route")
            return response

        sources = {"csv": CSV, "ics": ICS, "gpx": GPX, "png": png()}
        sources.update({fmt:next(row["example_arguments"]["text"].encode() for row in inventory
                                 if row["route"]==name) for fmt,name in READERS.items()})
        for fmt in ("xlsx", "ods"):
            path = tmp / ("input." + fmt)
            need("doc."+fmt+"_create" in local, "Fixture creation must be offline")
            meta = cli("doc."+fmt+"_create", "--out", path.name,
                       data=json.dumps(dict(headers=HEADERS, rows=ROWS)).encode())
            sources[fmt] = path.read_bytes()
            need(sha(sources[fmt]) == meta["sha256"], "Office fixture integrity")
        invalid = {"csv": b"Code,Code\n1,2\n", "ics": ICS.replace(b"T080000Z", b"T080000"),
                   "png": png()[:-3], "gpx": GPX.replace(b'lat="0"', b'lat="99"'),
                   "ods": sources["ods"][:-30], "xlsx": sources["xlsx"][:-30]}
        invalid.update({"md":b"# Project\n\x60\x60\x60text\nMissing close\n", "srt":b"broken\n00:70", "project":b"missing,owner\nxx,1",
                        "cashbook":b"date,description,amount\n2026-04-31,Sale,4.123\n"})
        for fmt, kind in KINDS.items():
            goal = "Build " + ("an " if kind[0] in "aeiou" else "a ") + kind + " pack"
            args = ["--goal", goal, "--format", fmt]
            if fmt=="project":
                args.extend(["--start","2026-04-06"])
            source = sources[fmt]
            plan = cli(*args, "--plan", data=source)
            need(plan["status"] == "TASK_PLANNED" and not plan["attempted"], "Planning dispatched")
            for iteration in (0, 1):
                path = tmp / f"{fmt}-{iteration}.zip"
                receipt = path.with_suffix(".json")
                meta = cli(*args, "--receipt", receipt.name, "--out", path.name, data=source)
                result = decode(receipt.read_bytes())
                raw = path.read_bytes()
                need(meta == dict(bytes=len(raw), status="TASK_EXECUTED", sha256=sha(raw))
                     and result["status"] == "TASK_EXECUTED", "CLI output and receipt")
                manifest = validate(fmt, plan, result, raw, local)
                if iteration:
                    need(raw == samples[fmt], "Pack replay differs")
                else:
                    samples[fmt] = raw
                    report["cases"].append(dict(format=fmt, goal=goal, sample="files/pack-"+fmt+".zip",
                        input_sha256=sha(source),
                        sha256=sha(raw), bytes=len(raw), **manifest))
            failed = tmp / ("bad-"+fmt+".zip")
            result = cli(*args, "--out", failed.name, data=invalid[fmt], fail=True)
            need(not failed.exists() and "file" not in result["artifact"], fmt+" invalid input emitted an artifact")
            need(result["status"] in ("TASK_PARTIAL", "TASK_BLOCKED", "REFUSED") and result["recovery"],
                 fmt+" should give actionable recovery after a failed step")
            denied = result.get("receipts", [])
            need(all(r["route"] in local for r in denied), "Non-local fallback")
            report["refusals"].append(dict(format=fmt, status=result["status"], input_sha256=sha(invalid[fmt]),
                                           steps=[dict(route=r["route"], status=r["status"]) for r in denied]))
        blank = tmp / "blank-md.zip"
        missing = cli("--goal", "Build a book pack", "--format", "md", "--out", blank.name, data=b"  \n", fail=True)
        need(not missing["attempted"] and not blank.exists() and "file" not in missing["artifact"]
             and (missing.get("missing_inputs") or missing.get("recovery") or missing.get("next_action")),
             "Empty manuscript needs clarification before execution")
        report["blank_input"] = {"status":missing["status"],"attempted":False,"file":False}
        VERIFY["verify_dir"](root, pin)
    public_calls = sum(s["route"] not in local for case in report["cases"]+report["refusals"] for s in case["steps"])
    report["summary"] = dict(cases=len(report["cases"]), replays=len(samples), refused=len(report["refusals"]),
                             public_calls=public_calls, receipts=sum(len(case["steps"]) for case in report["cases"]),
                             artifacts=sum(len(case["files"]) for case in report["cases"]))
    directory = output.parent / "files"
    directory.mkdir(parents=True, exist_ok=True)
    for fmt, data in samples.items():
        (directory / ("pack-"+fmt+".zip")).write_bytes(data)
    output.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=BUILD/"pocket.zip")
    parser.add_argument("--output", type=Path, default=BUILD/"evidence"/"packs.json")
    options = parser.parse_args()
    check(options.archive, options.output)
