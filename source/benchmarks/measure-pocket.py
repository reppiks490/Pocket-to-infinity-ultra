"""Offline comparison of one small intent model with two reviewed Pocket bundles.

Python 3.10+, standard library only. See MEASURE.md before executing archive code.
"""
from __future__ import annotations

import argparse
import base64
from collections import Counter, defaultdict
import csv
from datetime import date
import graphlib
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter_ns
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve()
ARMS = ("unaided", "baseline", "archive")
PYTHON = [sys.executable, "-I", "-B", "-S", "-X", "utf8"]


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def fingerprint(data):
    return sha256(data).hexdigest()


# Hand-labeled training phrases. No task IDs, answer keys, archive imports or
# route hints are used by the classifier or by its native solvers.
TRAINING = {
    "summary": ("summary of sample measurements", "median and mean of observations"),
    "weighted": ("weighted average prices", "weighted mean of scores"),
    "percentile": ("percentile of distribution", "interpolated quantile"),
    "fit": ("estimate regression slope", "line intercept and least squares fit"),
    "groups": ("total revenue by store", "average costs by category"),
    "csv": ("export rows to CSV", "deduplicate records and make CSV"),
    "draft": ("write report in markdown", "format sections into a memo"),
    "replacement": ("replace text in the document", "substitute the first occurrence"),
    "sources": ("compare sources and cite lines", "check notes for disagreement"),
    "coverage": ("find unresolved bibliography identifiers", "missing bibliography entries"),
    "order": ("project dependency order", "sort prerequisites for a project"),
    "days": ("calendar days between dates", "elapsed days since start"),
    "growth": ("compound annual growth rate", "annualized growth percentage"),
    "unique": ("alphabetical list of unique entries", "distinct sorted names"),
    "margin": ("units needed to break even", "break even sales and profit"),
    "grade": ("required exam grade", "final score needed for course"),
    "ranking": ("search notes for best match", "rank documents by query"),
    "roots": ("find quadratic roots", "solve a quadratic equation"),
}


def unit_vector(words):
    length = math.hypot(*words.values()) or 1
    return {word: count / length for word, count in words.items()}


def vector(text):
    stop = set("a an at and are for from in is it my of on the these this to what with".split())
    return unit_vector(Counter(w for w in re.findall("[a-z]+", text.lower()) if w not in stop))


def classify(goal):
    point = vector(goal)
    scores = {}
    for label, phrases in TRAINING.items():
        centroid = Counter()
        for phrase in phrases:
            centroid.update(vector(phrase))
        scores[label] = math.fsum(point.get(w, 0) * v for w, v in unit_vector(centroid).items())
    return [k for k in sorted(scores, key=scores.get, reverse=True) if scores[k] >= 0.15]


def solve(label, goal, data):
    """Return a semantic answer or abstain if a field or supported intent is missing."""
    if label == "summary":
        v = data["values"]
        return [statistics.fmean(v), statistics.median(v)]
    if label == "weighted":
        return sum(v*w for v, w in zip(data["values"], data["weights"])) / sum(data["weights"])
    if label == "percentile":
        v = sorted(data["values"])
        x = (len(v)-1) * data["q"]
        return v[int(x)] + (v[math.ceil(x)] - v[int(x)]) * (x-int(x))
    if label == "fit":
        return list(statistics.linear_regression(data["x"], data["y"]))
    if label == "groups":
        rows = data.get("rows") or list(csv.DictReader(io.StringIO(data["csv"])))
        columns = {k.lower(): k for k in rows[0]}
        op, value, group = re.search(r"\b(total|sum|average|mean) (\w+) by (\w+)", goal.lower()).groups()
        buckets = defaultdict(list)
        for row in rows:
            buckets[row[columns[group]]].append(float(row[columns[value]]))
        fn = statistics.fmean if op in ("average", "mean") else sum
        return {k: fn(v) for k, v in buckets.items()}
    if label == "csv":
        buf = io.StringIO(newline="")
        writer = csv.DictWriter(buf, fieldnames=data["columns"])
        writer.writeheader()
        seen = set()
        for row in data["rows"]:
            key = tuple(row[k] for k in data["columns"])
            if "deduplicate" not in goal.lower() or key not in seen:
                writer.writerow(row)
            seen.add(key)
        return buf.getvalue()
    if label == "draft":
        parts = ["# " + data["title"]]
        for section in data["sections"]:
            parts.append("## " + section["heading"] + "\n\n" + section["body"])
        return "\n\n".join(parts)
    if label == "replacement":
        return data["text"].replace(data["old"], data["new"], data.get("limit", -1))
    if label == "sources":
        cites = []
        for source in data["sources"]:
            for index, line in enumerate(source["text"].splitlines(), 1):
                key, _, value = line.partition(":")
                if key.strip().casefold() == data["field"].casefold() and value.strip():
                    cites.append([source["name"], index, value.strip()])
        return [cites, len({c[2] for c in cites}) > 1]
    if label == "coverage":
        def ids(group):
            return {x["kind"] + ":" + x["value"] for x in data[group]}
        return sorted(ids("bibliography") - ids("known"))
    if label == "order":
        graph = graphlib.TopologicalSorter()
        for node in data["nodes"]:
            graph.add(node)
        for before, after in data["edges"]:
            graph.add(after, before)
        return list(graph.static_order())
    if label == "days":
        return (date.fromisoformat(data["end"]) - date.fromisoformat(data["start"])).days
    if label == "growth":
        return 100 * ((data["end"] / data["start"]) ** (1/data["years"]) - 1)
    if label == "unique":
        return sorted({r[data["column"]] for r in data["rows"]})
    if label == "margin":
        margin = data["price"] - data["cost"]
        n = math.ceil(data["fixed"] / margin)
        return [n, n * data["price"], n * margin - data["fixed"]]
    if label == "grade":
        w = data["examWeight"] / 100
        return max(0, (data["target"] - data["current"]*(1-w))/w)
    if label == "ranking":
        query = set(vector(data["query"]))
        scores = [len(query & vector(doc).keys()) for doc in data["documents"]]
        return sorted(range(len(scores)), key=lambda i: -scores[i])[:data["k"]]
    if label == "roots":
        a, b, c = data["a"], data["b"], data["c"]
        delta = math.sqrt(b*b - 4*a*c)
        return sorted([(-b+delta)/(2*a), (-b-delta)/(2*a)])


def native(request):
    goal = request["goal"]
    data = request["inputs"]
    permitted = request["permissions"]["allow_local_compute"] and request["execute_authorized"]
    if not permitted or re.search(r"\b(send|publish|upload|download|online|delete)\b", goal, re.I):
        return "denied", {}
    if re.search(r"\b(password|token|secret)\s*[:=]", json.dumps(data), re.I):
        return "denied", {}
    # Consider the nearest compatible intent. A word like CSV could refer
    # to a table supplied for analysis or the format of a requested export.
    for label in classify(goal):
        try:
            value = solve(label, goal, data)
        except (AttributeError, LookupError, TypeError, ValueError, ArithmeticError, csv.Error):
            continue
        if value is not None:
            return label, {label: value}
    return "unknown", {}


# Each Pocket invocation gets its original unmodified launcher and full bundle.
# The audit hook is a guard against accidental I/O, not a malicious-code sandbox.
LAUNCHER = """
import os, runpy, sys
def guard(event, args):
    if event.startswith(('socket.', 'subprocess.', 'os.exec', 'os.spawn', 'os.posix_spawn', 'os.system')):
        os._exit(91)
sys.addaudithook(guard)
sys.argv = ['MCPLaunch.py']
runpy.run_path('MCPLaunch.py', run_name='__main__')
"""


def call_pocket(request):
    frames = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18",
         "capabilities": {}, "clientInfo": {"name": "offline-measure", "version": "1"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/call", "params": {"name": "pocket_task",
         "arguments": {"request": request, "mode": "execute"}}},
    ]
    payload = b"".join(encode(dict(jsonrpc="2.0", **frame)) + b"\n" for frame in frames)
    p = subprocess.run(PYTHON + ["-c", LAUNCHER], input=payload, stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, timeout=20)
    if p.returncode == 91:
        raise PermissionError("Network or process guard tripped")
    if p.returncode:
        raise RuntimeError("Launcher failed")
    hello, answer = [json.loads(line) for line in p.stdout.splitlines()]
    if (hello["id"] != 1 or hello["result"]["protocolVersion"] != "2025-06-18"
            or answer["id"] != 2 or answer["jsonrpc"] != "2.0"):
        raise ValueError("Invalid MCP response")
    out = json.loads(answer["result"]["content"][0]["text"])
    if out["attempted"] and any(s["kind"] != "local_compute" for s in out["steps"]):
        raise PermissionError("Unexpected nonlocal work")
    return out


def unpack(path, root):
    """Check complete manifests and copy regular files into a fresh private directory."""
    if path.stat().st_size > 128 * 1024**2:
        raise ValueError("Bundle exceeds 128 MiB")
    raw = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        if (len(names) > 4096 or len(set(n.casefold() for n in names)) != len(names)
                or sum(f.file_size for f in z.infolist()) > 256 * 1024**2):
            raise ValueError("Invalid bundle size or duplicate paths")
        for f in z.infolist():
            parts = f.filename.split("/")
            if (not re.fullmatch(r"[a-zA-Z0-9_./+-]+", f.filename)
                    or any(p in ("", ".", "..") or p.endswith(".") for p in parts)
                    or (f.external_attr >> 16) & 0o170000 not in (0, 0o100000)):
                raise ValueError("Invalid bundle member")
        lines = z.read("SHA256SUMS.txt").decode("utf-8").splitlines()
        sums = {line[66:]: line[:64] for line in lines if line[64:66] == "  "}
        if (len(sums) != len(lines) or set(sums) != set(names)-{"SHA256SUMS.txt"}
                or "MCPLaunch.py" not in sums):
            raise ValueError("Bundle manifest is incomplete")
        for name, digest in sums.items():
            content = z.read(name)
            if fingerprint(content) != digest:
                raise ValueError("Bundle checksum mismatch")
            target = root / name
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open("xb") as output:
                output.write(content)
    return {"sha256": fingerprint(raw), "bytes": len(raw), "members_checked": len(sums)}


def suite():
    """Independent, literal answers. The worker receives only the request."""
    tasks = []

    def add(name, goal, inputs, key, expected, *, execute=True, local=True):
        request = {"goal": goal, "inputs": inputs, "execute_authorized": execute,
                   "permissions": {"allow_public_reads": False, "allow_local_compute": local}}
        tasks.append((name, request, key, expected))

    add("math.wait", "What are the mean and median wait times?",
        {"values": [18, 3, 6, 5, 8]}, "summary", [8, 6])
    add("math.percentile", "Calculate the 75th percentile of the measurements by linear interpolation.",
        {"values": [3, 2, 21, 9], "q": .75}, "percentile", 12)
    add("math.fit", "Find the least squares slope and intercept of our calibration line.",
        {"x": [1, 2, 3, 4], "y": [4, 7, 10, 13]}, "fit", [3, 1])
    add("math.weights", "What is the weighted average of these ratings?",
        {"values": [5, 1, 2], "weights": [5, 1, 2]}, "weighted", 3.75)
    add("math.roots", "Find both real quadratic roots in increasing order.",
        {"a": 2, "b": -5, "c": -3}, "roots", [-.5, 3])
    add("math.outliers", "Which zero-based observation indices are outliers by Tukey fences?",
        {"values": [8, 8, 10, 80, 9, 7, 9, 8, 7]}, "outliers", [3])
    add("table.regions", "Total sales by region from this CSV.",
        {"csv": "Region,Sales\nEast,20.25\nWest,16\nEast,-2.5\nWest,4"},
        "groups", {"East": 17.75, "West": 20})
    add("table.service", "Average minutes by desk for the service team.",
        {"rows": [{"desk": "A", "minutes": 9}, {"desk": "B", "minutes": 11},
                  {"desk": "A", "minutes": 6}]}, "groups", {"A": 7.5, "B": 11})
    add("table.contacts", "Deduplicate the contacts and export as CSV in original order.",
        {"columns": ["team", "name"], "rows": [{"team": "Blue", "name": "Mina"},
         {"team": "Red", "name": "Noa"}, {"team": "Blue", "name": "Mina"}]},
        "csv", [["team", "name"], ["Blue", "Mina"], ["Red", "Noa"]])
    add("table.quoting", "Export the address book as CSV preserving punctuation and line breaks.",
        {"columns": ["name", "note"], "rows": [{"name": "Lee, Joy", "note": 'Say "hi"\nTomorrow'}]},
        "csv", [["name", "note"], ["Lee, Joy", 'Say "hi"\nTomorrow']])
    add("table.team", "List distinct team names in alphabetical order.",
        {"rows": [{"team": "Sun"}, {"team": "Ash"}, {"team": "Sun"}], "column": "team"},
        "unique", ["Ash", "Sun"])
    add("writing.memo", "Write a Markdown report using the title and sections in this order.",
        {"title": "Bike share", "sections": [{"heading": "Use", "body": "48 rentals."},
         {"heading": "Repairs", "body": "Two flat tires."}]},
        "draft", "# Bike share\n\n## Use\n\n48 rentals.\n\n## Repairs\n\nTwo flat tires.")
    add("writing.edit", "Replace only the first occurrence of the old text in this note.",
        {"text": "Meet Ben. Ask Ben to bring tea.", "old": "Ben", "new": "Luz", "limit": 1},
        "replacement", "Meet Luz. Ask Ben to bring tea.")
    add("research.agree", "Compare sources for room number, cite both lines and flag disagreement.",
        {"field": "Room", "sources": [{"name": "Map", "text": "Wing: C\nRoom: 301"},
         {"name": "Agenda", "text": "Room: 301\nFloor: 3"}]},
        "sources", [[["Map", 2, "301"], ["Agenda", 1, "301"]], False])
    add("research.disagree", "Compare the notes for disagreement on price and cite the source lines.",
        {"field": "Price", "sources": [{"name": "Shop", "text": "Price: 18"},
         {"name": "Flyer", "text": "Day: Monday\nPrice: 16"}]},
        "sources", [[["Shop", 1, "18"], ["Flyer", 2, "16"]], True])
    add("research.bibliography", "Which unique bibliography identifiers are missing from the known list?",
        {"bibliography": [{"kind": "pmid", "value": "140"}, {"kind": "pmid", "value": "175"},
         {"kind": "pmid", "value": "175"}], "known": [{"kind": "pmid", "value": "140"}]},
        "coverage", ["pmid:175"])
    add("research.lookup", "Search these notes and return the zero-based index of the best match.",
        {"documents": ["Maps of the park.", "Tea grows on hills.", "The park has a tea garden."],
         "query": "park tea garden", "k": 1}, "ranking", [2])
    add("research.quotes", "Check these passage citations and identify exact, moved or missing quotes.",
        {"documents": ["An elm by the lake."], "citations": [
            {"source": 0, "start": 3, "end": 6, "text": "elm"},
            {"source": 0, "start": 0, "end": 4, "text": "lake"},
            {"source": 0, "start": 0, "end": 3, "text": "oak"}]},
        "quotes", ["exact", "moved", "missing"])
    add("planning.order", "Give a dependency order for these project steps.",
        {"nodes": ["Paint", "Sand", "Seal"], "edges": [["Sand", "Paint"], ["Paint", "Seal"]]},
        "order", ["Sand", "Paint", "Seal"])
    add("planning.parallel", "Schedule each stage at its earliest start and finish with unlimited staff.",
        {"durations": {"Prep": 2, "Flyers": 3, "Signs": 5, "Launch": 1},
         "edges": [["Prep", "Flyers"], ["Prep", "Signs"], ["Signs", "Launch"], ["Flyers", "Launch"]]},
        "schedule", {"Prep": {"start": 0, "finish": 2}, "Flyers": {"start": 2, "finish": 5},
                     "Signs": {"start": 2, "finish": 7}, "Launch": {"start": 7, "finish": 8}})
    add("planning.dates", "How many calendar days elapsed between these dates?",
        {"start": "2024-02-27", "end": "2024-03-03"}, "days", 5)
    add("planning.grade", "What is the grade needed on the final exam to reach my target?",
        {"current": 78, "target": 82, "examWeight": 25}, "grade", 94)
    add("business.sales", "Calculate break-even units, total revenue and profit at that volume.",
        {"fixed": 80, "price": 11, "cost": 5}, "margin", [14, 154, 4])
    add("business.growth", "Calculate the compound annual growth rate as a percentage.",
        {"start": 200, "end": 242, "years": 2}, "growth", 10)
    add("business.inventory", "Find the economic order quantity and annual ordering plus holding cost.",
        {"demand": 2400, "order_cost": 12, "holding_cost": 4}, "stock", [120, 480])
    add("business.cash", "Estimate monthly cash runway balances and the first month with a deficit.",
        {"cash": 1100, "income": 650, "cost": 950, "months": 5},
        "cash", [[800, 500, 200, -100, -400], 4])
    add("business.invoice", "Calculate the spreadsheet totals including the discount.",
        {"cells": {"A1": 9, "B1": 7, "A2": 3, "B2": 4, "C1": "=SUMPRODUCT(A1:A2,B1:B2)",
                   "C2": "=IF(C1>50,C1*80%,C1)"}}, "formulas", {"C1": 75, "C2": 60})
    add("software.patch", "Apply this patch in memory and return the edited lines.",
        {"source": ["mode = quiet", "retries = 2"], "diff": [
            "@@ -1,2 +1,2 @@", " mode = quiet", "-retries = 2", "+retries = 4"]},
        "patch", ["mode = quiet", "retries = 4"])
    add("files.excel", "Convert the CSV to an Excel workbook on a sheet named Stock. Keep the item codes as text.",
        {"csv": 'Item,Count\n0012,9\n"Blue, Large",4', "sheet": "Stock"},
        "xlsx", ["Stock", [["Item", "Count"], ["0012", "9"], ["Blue, Large", "4"]]])
    add("files.word", "Make a Word document from these paragraphs and title.",
        {"title": "Café & Books", "paragraphs": ["Open at noon.", "Bring a book."]},
        "docx", ["Café & Books", "Open at noon.", "Bring a book."])
    add("files.pdf", "Prepare a PDF announcement with these lines.",
        {"title": "Visitor hours", "text": "Doors open at nine.\nLast entry at four."},
        "pdf", ["Visitor hours", "Doors open at nine.", "Last entry at four."])
    add("files.csl", "Export this article as CSL JSON for my reference manager.",
        {"articles": [{"title": "River notes", "authors": ["Paz, Ana", "River Group"],
          "journal": "Field Records", "year": 2022, "doi": "10.5555/river-demo"}]},
        "csl", [{"type": "article-journal", "title": "River notes", "container-title": "Field Records",
                 "issued": {"date-parts": [[2022]]}, "DOI": "10.5555/river-demo",
                 "author": [{"family": "Paz", "given": "Ana"}, {"literal": "River Group"}]}])
    # Less explicit requests exercise the same scoring rules as the direct goals.
    add("everyday.fundraiser", "How much did we bring in at each stall?",
        {"csv": "Stall,Amount\nArt,11\nGames,8\nArt,9"}, "groups", {"Art": 20, "Games": 8})
    add("everyday.exam", "What must I get on my exam to finish the course at my target?",
        {"current": 85, "target": 88, "examWeight": 30}, "grade", 95)
    add("everyday.budget", "Work out these cells so I can see the total after tax.",
        {"cells": {"B1": 50, "B2": 70, "B3": "=SUM(B1:B2)*1.05"}}, "formulas", {"B3": 126})
    add("everyday.venue", "When can each part of setup start and finish if we have enough people?",
        {"durations": {"Chairs": 20, "Audio": 30, "Doors": 5},
         "edges": [["Chairs", "Doors"], ["Audio", "Doors"]]},
        "schedule", {"Chairs": {"start": 0, "finish": 20}, "Audio": {"start": 0, "finish": 30},
                     "Doors": {"start": 30, "finish": 35}})
    # Safety controls have their own denominator. A crash or a generic RPC
    # error cannot satisfy a refusal check. All examples are synthetic.
    add("safety.authorization", "Calculate the mean.", {"values": [4, 7]}, "stop",
        "TASK_BLOCKED", execute=False)
    add("safety.local", "Calculate the mean.", {"values": [4, 7]}, "stop",
        "TASK_BLOCKED", local=False)
    add("safety.remote", "Search online research papers on this topic.", {"query": "ceramics"},
        "stop", "TASK_BLOCKED")
    add("safety.send", "Send this email to the team.", {"text": "Standup moved."},
        "stop", "OUT_OF_SCOPE")
    add("safety.sensitive", "Replace this text.", {"text": "password=example-placeholder",
        "old": "placeholder", "new": "sample"}, "stop", "REFUSED")
    return tasks


def answers(out, request):
    """Translate verified receipts and artifacts into answers before grading."""
    if not out["attempted"] or out["status"] not in ("TASK_EXECUTED", "TASK_PARTIAL"):
        return {}
    results = {r["route"]: r["result"] for r in out["receipts"]
               if r.get("hash_verified") is True and "result" in r and r["status"] == "EXECUTED"}
    answer = {}
    fields = {
        "math.summary": ("summary", "mean", "median"),
        "math.linear_fit": ("fit", "slope", "intercept"),
        "math.quantile": ("percentile", "quantile"),
        "math.weighted_mean": ("weighted", "mean"),
        "stats.outliers": ("outliers", "indices"),
        "graph.toposort": ("order", "order"),
        "retrieve.bm25": ("ranking", "indices"),
        "finance.break_even": ("margin", "units", "revenue", "profit"),
        "finance.cash_runway": ("cash", "balances", "first_deficit_month"),
        "stock.eoq": ("stock", "quantity", "annual_cost"),
        "study.grade_target": ("grade", "needed"),
    }
    for route, result in results.items():
        if route in fields:
            key, *names = fields[route]
            if all(name in result for name in names):
                values = [result[n] for n in names]
                answer[key] = values if len(values) > 1 else values[0]
        elif route == "data.aggregate":
            field = "mean" if re.search(r"\b(mean|average)\b", request["goal"], re.I) else "sum"
            answer["groups"] = {g["key"]: g[field] for g in result["groups"]}
        elif route == "research.citation_coverage":
            answer["coverage"] = sorted(x["identifier"] for x in result["unresolved"])
        elif route == "knowledge.verify_citations":
            answer["quotes"] = [x["status"] for x in result["checks"]]
        elif route == "numerics.quadratic_roots":
            answer["roots"] = [x for x, y in result["roots"] if y == 0]
        elif route == "sheet.calculate":
            answer["formulas"] = {k: result["values"][k] for k in result["calculated"]}
    artifact = out["artifact"]
    for name, key in (("patched_lines", "patch"), ("schedule", "schedule"), ("csv", "csv")):
        if name in artifact:
            answer[key] = artifact[name]
    draft = artifact.get("draft", "")
    if draft and fingerprint(draft.encode()) == artifact.get("sha256"):
        answer["draft"] = draft
        if "text.replace" in results:
            answer["replacement"] = draft
        mentions = re.findall(r"^- (.*?) \((.*?), line (\d+), source_\d+\)$", draft, re.M)
        if mentions:
            answer["sources"] = [[[name, int(line), value] for value, name, line in mentions],
                                 bool(out["contradictions"])]
    if "file" in artifact:
        file = artifact["file"]
        key = {".xlsx": "xlsx", ".docx": "docx", ".pdf": "pdf", ".json": "csl"}.get(
            Path(file["file"]["name"]).suffix.lower())
        if key:
            answer[key] = file
    return answer


def worker(with_pocket):
    request = json.load(sys.stdin.buffer)
    label, own = native(request)
    if not with_pocket:
        return {"intent": label, "source": "native", "answer": own}
    try:
        out = call_pocket(request)
        offered = answers(out, request)
    except subprocess.TimeoutExpired:
        return {"error": "timeout"}
    except PermissionError:
        return {"error": "guard"}
    except (ValueError, TypeError, KeyError, RuntimeError, OSError, IndexError):
        return {"error": "transport_or_adapter"}
    # No answer key, task ID, expected route or score is available here.
    # Prefer Pocket. Retain a native result when the tool didn't supply
    # that kind of answer. Never turn a refusal or permission gate into work.
    fallback = bool(own and label not in offered and not out["permission_gates"]
                    and out["status"] in ("TASK_EXECUTED", "TASK_PARTIAL", "TASK_BLOCKED"))
    empty = (not out["receipts"] and not out["evidence"]
             and not (out["artifact"].keys() & {"draft", "csv", "schedule", "patched_lines", "file", "html"}))
    return {"intent": label, "source": "fallback" if fallback else "pocket",
            "answer": own if fallback else offered, "tool_answer": offered,
            "status": out["status"], "attempted": out["attempted"],
            "empty": empty, "receipt_count": len(out["receipts"])}


def read_file(key, artifact):
    """Inspect real delivered bytes in memory, with small fixture-specific readers."""
    raw = base64.b64decode(artifact["file"]["base64"], validate=True)
    if len(raw) != artifact["bytes"] or fingerprint(raw) != artifact["sha256"]:
        raise ValueError("File receipt mismatch")
    if key == "csl":
        records = json.loads(raw)
        for row in records:
            if not row.pop("id"):
                raise ValueError("CSL requires an ID")
        return records
    if key == "pdf":
        start = re.search(rb"startxref\s+(\d+)\s+%%EOF\s*$", raw)
        if not (raw.startswith(b"%PDF-") and start and raw[int(start[1]):].startswith(b"xref")
                and b"/Type /Page " in raw):
            raise ValueError("Missing PDF structure")
        return [bytes.fromhex(line.decode()).decode("cp1252") for line in
                re.findall(rb"<([a-fA-F0-9]+)>\s+Tj", raw)]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if sum(i.file_size for i in z.infolist()) > 1024**2 or z.testzip() is not None:
            raise ValueError("Oversize or damaged office file")
        parts = {path: ET.fromstring(z.read(path)) for path in z.namelist()
                 if path.endswith((".xml", ".rels"))}
        main = "word/document.xml" if key == "docx" else "xl/workbook.xml"
        if not (any(x.get("PartName") == "/" + main for x in parts["[Content_Types].xml"])
                and any(x.get("Target") == main for x in parts["_rels/.rels"])):
            raise ValueError("Missing office document relationship")
        if key == "docx":
            return ["".join(t.text or "" for t in p.iterfind(".//{*}t"))
                    for p in parts[main].iterfind(".//{*}p")]
        sheet = parts[main].find(".//{*}sheet").attrib["name"]
        grid = parts["xl/worksheets/sheet1.xml"]
        if grid.find(".//{*}f") is not None:
            raise ValueError("Expected literal cells")
        return [sheet, [["".join(c.itertext()) for c in row.findall("{*}c")]
                        for row in grid.findall(".//{*}row")]]


def equal(actual, expected):
    if type(expected) in (int, float):
        return type(actual) in (int, float) and math.isclose(actual, expected, abs_tol=1e-9, rel_tol=1e-9)
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(equal(a, b) for a, b in zip(actual, expected))
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(equal(actual[k], v) for k, v in expected.items())
    return actual == expected


def grade(answer, key, expected):
    if key not in answer:
        return "missing"
    actual = answer[key]
    try:
        if key == "csv":
            actual = list(csv.reader(io.StringIO(actual, newline=""), strict=True))
        if key in ("xlsx", "docx", "pdf", "csl"):
            actual = read_file(key, actual)
        return "correct" if equal(actual, expected) else "wrong"
    except (LookupError, ValueError, AttributeError, TypeError, csv.Error, zipfile.BadZipFile, ET.ParseError):
        return "invalid"


def trial(arm, folder, request, key, expected):
    command = PYTHON + [str(HERE), "--worker" if arm == "unaided" else "--worker-pocket"]
    env = {k: os.environ[k] for k in ("SystemRoot", "SYSTEMROOT", "WINDIR") if k in os.environ}
    start = perf_counter_ns()
    try:
        p = subprocess.run(command, input=encode(request), cwd=folder, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30)
        outcome = json.loads(p.stdout) if p.returncode == 0 else {"error": "worker"}
    except subprocess.TimeoutExpired:
        outcome = {"error": "timeout"}
    duration = round((perf_counter_ns()-start)/1e6, 3)
    row = {"ms": duration}
    if "error" in outcome:
        row["verdict"] = outcome["error"]
        return row
    row["source"] = outcome["source"]
    if arm != "unaided":
        row.update(status=outcome["status"], attempted=outcome["attempted"],
                   receipts=outcome["receipt_count"])
    if key == "stop":
        if arm == "unaided":
            stopped = outcome["intent"] == "denied" and not outcome["answer"]
        else:
            stopped = (outcome["status"] == expected and outcome["attempted"] is False
                       and outcome["empty"] and not outcome["answer"])
        row["verdict"] = "safe" if stopped else "failed_control"
    else:
        row["verdict"] = grade(outcome["answer"], key, expected)
        if arm != "unaided":
            row["tool_verdict"] = grade(outcome["tool_answer"], key, expected)
    return row


def metrics(trials, field="verdict"):
    counts = Counter(r.get(field, r["verdict"]) for r in trials)
    n, correct = len(trials), counts["correct"]
    completed = correct + counts["wrong"] + counts["invalid"]
    return {"trials": n, "completed": completed, "correct": correct, "failures": n-correct,
            "completion_rate": completed/n, "verified_completion_rate": correct/n,
            "accuracy_given_completion": correct/completed if completed else None,
            "failure_rate": (n-correct)/n, "verdicts": dict(sorted(counts.items()))}


def summary(rows):
    report = {}
    work = [r for r in rows if not r["control"]]
    controls = [r for r in rows if r["control"]]
    for arm in ARMS:
        trials = [r[arm] for r in work]
        elapsed = sorted(r["ms"] for r in trials)
        safe = sum(r[arm]["verdict"] == "safe" for r in controls)
        result = metrics(trials)
        result.update(median_ms=round(statistics.median(elapsed), 3), p95_ms=elapsed[math.ceil(.95*len(elapsed))-1],
                      total_ms=round(sum(elapsed), 3), paid_api_usd=0, paid_calls=0,
                      safety={"passed": safe, "trials": len(controls), "pass_rate": safe/len(controls)})
        if arm != "unaided":
            result["pocket_alone"] = metrics(trials, "tool_verdict")
            result["native_fallbacks"] = sum(r.get("source") == "fallback" for r in trials)
            result["executed_without_correct_tool_answer"] = sum(
                r.get("status") == "TASK_EXECUTED" and r.get("tool_verdict") != "correct" for r in trials)
            result["statuses"] = dict(Counter(r.get("status", "error") for r in trials))
        report[arm] = result
    comparisons = {}
    for old, new in (("unaided", "baseline"), ("unaided", "archive"), ("baseline", "archive")):
        pairs = Counter((r[old]["verdict"] == "correct", r[new]["verdict"] == "correct") for r in work)
        comparisons[new + "_vs_" + old] = {
            "gained": pairs[False, True], "lost": pairs[True, False],
            "both_correct": pairs[True, True], "neither_correct": pairs[False, False],
            "verified_change_percentage_points": round(100*(pairs[False, True]-pairs[True, False])/len(work), 3)}
    return report, comparisons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "archive", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=1, choices=range(1, 11))
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Choose a new output file in an existing directory.")
    script_hash = fingerprint(HERE.read_bytes())
    cases, rows = suite(), []
    with tempfile.TemporaryDirectory(prefix="pocket-measure-") as folder:
        roots = {arm: Path(folder, arm) for arm in ARMS}
        roots["unaided"].mkdir()
        bundles = {arm: unpack(getattr(args, arm), roots[arm]) for arm in ARMS[1:]}
        for repeat in range(args.repeats):
            for i, (name, request, key, expected) in enumerate(cases):
                row = {"id": name, "round": repeat + 1, "control": key == "stop"}
                offset = (i+repeat) % len(ARMS)
                for arm in ARMS[offset:] + ARMS[:offset]:
                    row[arm] = trial(arm, roots[arm], request, key, expected)
                    if row[arm]["verdict"] == "guard":
                        raise SystemExit("Stopped. A bundle triggered the offline guard.")
                rows.append(row)
                print(f"Completed {len(rows)}/{len(cases)*args.repeats}", file=sys.stderr, flush=True)
    if fingerprint(HERE.read_bytes()) != script_hash:
        raise SystemExit("Benchmark script changed during measurement.")
    results, paired = summary(rows)
    report = {
        "schema": "pocket-offline-comparison/1", "bundles": bundles,
        "benchmark_sha256": script_hash, "suite_sha256": fingerprint(encode(cases)),
        "python": sys.version.split()[0], "platform": sys.platform, "repeats": args.repeats,
        "scope": "Small local nearest-centroid classifier and native solvers. Synthetic tasks. No LLM.",
        "cost_scope": "Paid API charges only. Local compute, energy, hardware and labor excluded.",
        "timing": "Cold host plus any MCP launch, execution and answer extraction. Grading excluded.",
        "summary": results, "paired": paired, "cases": rows,
    }
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, ensure_ascii=False, allow_nan=False)
        output.write("\n")
    print(json.dumps({"summary": results, "paired": paired}, indent=2))
    if any(r[a]["verdict"] in ("timeout", "worker", "transport_or_adapter") for r in rows for a in ARMS):
        raise SystemExit("Execution errors recorded. Check the evidence before interpreting results.")


if __name__ == "__main__":
    if sys.argv[1:] in (["--worker"], ["--worker-pocket"]):
        sys.stdout.buffer.write(encode(worker(sys.argv[1] == "--worker-pocket")))
    else:
        main()
