"""Bounded, local artifacts composed from Pocket operations and fixed page templates."""
import base64
import csv
from decimal import Decimal
import io
import re

from portable_native.a_exchange import time_exchange
from portable_text import text_ops
from . import domain_pages as pages


def _fields(data, required, optional=()):
    if type(data) is not dict or not set(required) <= data.keys() <= set(required) | set(optional):
        raise ValueError("Required fields: " + ", ".join(required) + ". Check for unexpected fields.")


def _text(value, limit=160):
    if type(value) is not str or not value.strip() or len(value) > limit or "\0" in value:
        raise ValueError(f"Use nonempty text of up to {limit} characters.")
    value.encode("utf8")
    return value


def _items(value, low, high):
    if type(value) is not list or not low <= len(value) <= high:
        raise ValueError(f"Supply an array with {low} to {high} entries.")
    return value


def _integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Supply a whole number between {low} and {high}.")
    return value


def dashboard(args):
    _fields(args, ("csv",), ("group", "metric", "title"))
    group = _text(args.get("group", "product"))
    metric = _text(args.get("metric", "sales"))
    title = _text(args.get("title", "Sales by product"))
    if metric == group:
        raise ValueError("Choose different columns for group and metric.")
    source = _text(args["csv"], 250_000).removeprefix("\ufeff")
    reader = csv.reader(io.StringIO(source, newline=""), strict=True)
    totals, amount, count = {}, Decimal(0), 0
    try:
        names = [cell.strip() for cell in next(reader, [])]
        if not names or not all(names) or len(set(names)) != len(names) or len(names) > 100:
            raise ValueError("Supply 1 to 100 unique nonempty CSV column names.")
        for role, name in (("metric", metric), ("group", group)):
            if name not in names:
                raise ValueError(f"Missing {role} column '{name}'. Map {role} to an existing CSV header.")
        g, m = names.index(group), names.index(metric)
        for row in reader:
            if not row:
                continue
            if len(row) != len(names):
                raise ValueError(f"CSV line {reader.line_num} does not match the header.")
            key, value = row[g].strip(), row[m].strip()
            if not key or len(key) > 160 or not re.fullmatch(r"[+-]?[0-9]{1,10}(?:\.[0-9]{1,4})?", value):
                raise ValueError(f"Check the group and decimal amount on CSV line {reader.line_num}.")
            item = Decimal(value)
            amount += item
            count += 1
            totals[key] = totals.get(key, Decimal(0)) + item
            if len(totals) > 500 or count > 10000:
                raise ValueError("Use at most 500 groups and 10,000 records.")
    except csv.Error as exc:
        raise ValueError(f"Invalid CSV near line {reader.line_num}.") from exc
    if not count or sum(totals.values()) != amount:
        raise ValueError("Supply data rows with reconcilable totals.")
    rows = [{"name": k, "value": float(v), "exact": str(v)} for k, v in totals.items()]
    return {"total": float(amount), "exact_total": str(amount), "count": count, "rows": rows,
            "artifact": pages.sales(title, group, metric, rows, str(amount), count)}


def evidence(args):
    _fields(args, ("documents", "query"))
    docs = _items(args["documents"], 1, 32)
    query = _text(args["query"], 500)
    seen, copies, passages, observations = {}, [], [], {}
    chars = 0
    for idx, doc in enumerate(docs, 1):
        _fields(doc, ("name", "text"))
        name, text = _text(doc["name"]), _text(doc["text"], 50000)
        chars += len(text)
        if chars > 100000:
            raise ValueError("Use at most 100,000 source characters in total.")
        normal = " ".join(text.split())
        if normal in seen:
            copies.append({"source": idx, "name": name, "duplicate_of": seen[normal]})
            continue
        seen[normal] = idx
        ranked = text_ops.rank({"text": text, "query": query, "limit": 20})
        for hit in ranked["matches"]:
            row = {"source": idx, "name": name, "sha256": ranked["source_sha256"], **hit}
            passages.append(row)
            for line in hit["text"].splitlines():
                numbers = list(re.finditer(r"(?<!\w)[+-]?[0-9]{1,16}(?:\.[0-9]+)?(?!\w)", line))
                if len(numbers) != 1 or not set(text_ops.tokens(line)).intersection(ranked["query_terms"]):
                    continue
                number = numbers[0]
                shape = " ".join((line[:number.start()] + " # " + line[number.end():]).casefold().split())
                by_value = observations.setdefault(shape, {})
                by_value.setdefault(Decimal(number.group()), {"source": idx, "value": number.group(), "line": line})
    conflicts = [list(v.values()) for v in observations.values() if len(v) > 1]
    passages.sort(key=lambda h: (-h["coverage"], -h["capped_hits"], h["source"], h["start"]))
    selected = passages[:20]
    note = ("Lexical matching only. Numeric flags compare matching lines with one changed number in the "
            "top 20 paragraphs per distinct source. Check context, dates and units.")
    report = ["# Evidence brief", note, "## Number differences"]
    for items in conflicts:
        report.extend(f"    [{v['source']}] {v['line']}" for v in items)
    if not conflicts:
        report.append("No matching differences found.")
    report.append("## Matching passages")
    for p in selected:
        report.append(f"    [{p['source']}] {' '.join(p['name'].split())} · {p['start']}–{p['end']}")
        report.append("\n".join("    " + line for line in p["text"].splitlines()))
    if copies:
        report.append("## Repeated documents")
        report.extend(f"- [{d['source']}] repeats [{d['duplicate_of']}]" for d in copies)
    return {"passages": selected, "duplicates": copies, "conflicts": conflicts,
            "offset_unit": "unicode_codepoint", "scope": note,
            "artifact": {"name": "evidence.md", "mime": "text/markdown", "text": "\n\n".join(report)}}


def captions(args):
    _fields(args, ("srt",), ("gap_ms", "min_duration_ms"))
    gap = _integer(args.get("gap_ms", 50), 0, 2000)
    minimum = _integer(args.get("min_duration_ms", 500), 1, 10000)
    cues = time_exchange.srt_read(_text(args["srt"], 50000))["cues"]
    before = time_exchange.audit(cues, minMs=minimum)
    repaired, changes = [], []
    for i, (start, end, text) in enumerate(cues):
        stop = min(end, cues[i + 1][0] - gap) if i + 1 < len(cues) else end
        if stop != end:
            if stop - start < minimum:
                raise ValueError(f"Cue {i + 1} cannot be trimmed to fit the requested gap and minimum duration.")
            changes.append({"cue": i + 1, "old_end_ms": end, "end_ms": stop})
        repaired.append([start, stop, text])
    after = time_exchange.audit(repaired, minMs=minimum)
    if after["overlap"]:
        raise ValueError("Unresolved cue overlap.")
    file = time_exchange.webvtt(repaired)["file"]
    return {"count": len(cues), "before": before, "after": after, "changes": changes,
            "transcript": time_exchange.transcript(repaired)["text"],
            "artifact": {"name": file["name"], "mime": file["mime"],
                         "text": base64.b64decode(file["base64"], validate=True).decode("utf8")}}


def quiz(args):
    _fields(args, ("title", "questions"))
    questions = _items(args["questions"], 1, 50)
    for q in questions:
        _fields(q, ("prompt", "choices", "correct_index"))
        _text(q["prompt"], 500)
        choices = [_text(c, 250) for c in _items(q["choices"], 2, 8)]
        if len(set(c.strip().casefold() for c in choices)) != len(choices):
            raise ValueError("Quiz choices must be distinct.")
        _integer(q["correct_index"], 0, len(choices) - 1)
    return {"count": len(questions), "artifact": pages.quiz(_text(args["title"]), questions)}


def storyboard(args):
    _fields(args, ("title", "scenes"))
    scenes = _items(args["scenes"], 1, 40)
    timeline, elapsed = [], 0
    for scene in scenes:
        _fields(scene, ("title", "seconds"))
        _text(scene["title"], 120)
        length = _integer(scene["seconds"], 1, 120)
        timeline.append({**scene, "start": elapsed, "end": elapsed + length})
        elapsed += length
    return {"duration": elapsed, "timeline": timeline,
            "artifact": pages.storyboard(_text(args["title"]), timeline)}


def app(args):
    _fields(args, ("title", "fields"))
    fields = [_text(f, 60).strip() for f in _items(args["fields"], 1, 12)]
    if len(set(k.casefold() for k in fields)) != len(fields):
        raise ValueError("Field names must be distinct.")
    return {"fields": fields, "artifact": pages.app(_text(args["title"]), fields)}


TOOLS = {
    "sales.dashboard": ("Group a CSV by category, reconcile decimal totals and build a sortable HTML report.",
                        {"csv": "product,region,sales\nPrints,North,140\nPhotos,South,220\nPrints,South,120",
                         "metric": "sales", "group": "product", "title": "Market sales"}, dashboard),
    "research.evidence": ("Check sources for repeated documents and possible numeric discrepancies.",
                          {"query": "tickets sold", "documents": [
                              {"name": "Box office", "text": "Tickets sold 184."},
                              {"name": "Producer", "text": "Tickets sold 218."},
                              {"name": "Forward", "text": "Tickets sold 184."}]}, evidence),
    "studio.captions": ("Audit and trim overlapping SRT cues, then produce WebVTT and a transcript.",
                        {"srt": "1\n00:00:01,000 --> 00:00:03,000\nWelcome to the show.\n\n"
                                "2\n00:00:02,900 --> 00:00:05,000\nHere is our first project.\n",
                         "gap_ms": 50, "min_duration_ms": 500}, captions),
    "studio.quiz": ("Generate an interactive self-grading HTML quiz from supplied answer keys.",
                    {"title": "Night sky", "questions": [{"prompt": "Which is a star?",
                     "choices": ["Venus", "The Sun", "Mars"], "correct_index": 1}]}, quiz),
    "studio.storyboard": ("Animate a timed, silent storyboard with original generated landscapes.",
                          {"title": "A day in the valley", "scenes": [
                              {"title": "First light", "seconds": 4},
                              {"title": "Crossing the ridge", "seconds": 5},
                              {"title": "Nightfall", "seconds": 4}]}, storyboard),
    "software.app": ("Build a standalone editable data tracker with JSON import and export.",
                     {"title": "Production tracker", "fields": ["Scene", "Owner", "Status"]}, app),
}
