"""Deterministic offline task comparison. Only warm timings depend on the host."""
import csv
import io
import json
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from roadmap import schedule
from study_evidence import audit
from study_model import assess


def cases():
    """Synthetic inputs with hand-calculated answers, shared by both methods."""
    before = "id,value\nsearch,300\nsave,120\npreview,90\n"
    for name, after, answer in [
        ("same order", "search,280\nsave,115\npreview,85",
         [["search", -20], ["save", -5], ["preview", -5]]),
        ("reordered export", "preview,85\nsearch,280\nsave,115",
         [["search", -20], ["save", -5], ["preview", -5]]),
        ("one route slower", "save,126\npreview,89\nsearch,240",
         [["search", -60], ["save", 6], ["preview", -1]]),
        ("route renamed", "search,280\nsave,115\nthumbnail,85", "reject"),
        ("duplicate key", "search,280\nsave,115\nsave,85", "reject"),
        ("truncated run", "search,280\nsave,115", "reject"),
    ]:
        yield "latency", name, dict(before=before, after="id,value\n" + after), answer

    pages = [
        dict(page=1, text="Study A. 30 of 50 finished. Median wait: 5 days."),
        dict(page=2, text="Study B. 24 of 50\nfinished. Median wait: 5 days."),
        dict(page=3, text="Pilot. Delay: 4 days. Delay: 4 days."),
    ]
    sources = [dict(id="memo", title="Pilot observations", pages=pages)]
    for name, text, quote, page, answer in [
        ("unique quote", "60% finished in A.", "30 of 50 finished", None,
         ["exact", 1, 9, "30 of 50 finished"]),
        ("page scoped", "Median wait in B was five days.", "Median wait: 5 days", 2,
         ["exact", 2, 28, "Median wait: 5 days"]),
        ("line wrap", "48% finished in B.", "24 of 50 finished", None,
         ["normalized", 2, 9, "24 of 50\nfinished"]),
        ("wrong page", "60% finished in B.", "30 of 50 finished", 2, ["not_found"]),
        ("two pages", "Median wait was five days.", "Median wait: 5 days", None, ["ambiguous"]),
        ("repeated line", "Delay was 4 days.", "Delay: 4 days", 3, ["ambiguous"]),
        ("false claim", "80% finished in A.", "30 of 50 finished", 1,
         ["exact", 1, 9, "30 of 50 finished"]),
    ]:
        claim = dict(id="c", source_id="memo", claim=text, quote=quote)
        if page:
            claim["page"] = page
        yield "citation", name, (sources, claim), answer

    # An added user request to verify the percentage. Preserve the plain quote
    # task above so the difference between locating and checking is visible.
    for text, answer in [("80%", "mismatch"), ("60%", "consistent")]:
        claim = dict(id="c", source_id="memo", claim=f"{text} finished in A.",
                     quote="30 of 50 finished", page=1, check_rate=True)
        yield "rate", f"check {text}", (sources, claim), answer

    # Friday 3 January 2025. Dates are inclusive. A and B feed a handoff C.
    for name, owner, days, holidays, answer in [
        ("parallel", "Lee", 1, [], ["03/03", "03/03", "06/06"]),
        ("weekend", "Lee", 2, [], ["03/06", "03/03", "07/07"]),
        ("same owner", "Jo", 2, [], ["03/06", "07/07", "08/08"]),
        ("Monday closed", "Lee", 2, ["2025-01-06"], ["03/07", "03/03", "08/08"]),
        ("owner and closure", "JO", 2, ["2025-01-06"], ["03/07", "08/08", "09/09"]),
    ]:
        tasks = [
            dict(id="A", title="Draft brief", owner="Jo", days=days, depends=[]),
            dict(id="B", title="Check figures", owner=owner, days=1, depends=[]),
            dict(id="C", title="Review", owner="Sam", days=1, depends=["A", "B"]),
        ]
        dates = [[k, "2025-01-" + span[:2], "2025-01-" + span[3:]]
                 for k, span in zip("ABC", answer, strict=True)]
        yield "plan", name, dict(start="2025-01-03", holidays=holidays, tasks=tasks), dates


def baseline(kind, data):
    if kind == "rate":
        # This method only locates text. Do not infer support from a hit.
        baseline("citation", data)
        return "unchecked"
    if kind == "latency":
        before, after = [list(csv.DictReader(io.StringIO(data[k]))) for k in ("before", "after")]
        if len(before) != len(after):
            return "reject"
        return [[a["id"], float(b["value"]) - float(a["value"])] for a, b in zip(before, after)]
    if kind == "citation":
        sources, claim = data
        q = claim["quote"]
        for p in sources[0]["pages"]:
            if "page" in claim and p["page"] != claim["page"]:
                continue
            start = p["text"].find(q)
            if start >= 0:
                return ["exact", p["page"], start, p["text"][start:start + len(q)]]
        return ["not_found"]

    # Dependency-first input, unlimited capacity, weekdays only.
    days = [date.fromisoformat(data["start"]) + timedelta(days=i) for i in range(14)]
    work = [d.isoformat() for d in days if d.weekday() < 5]
    ends, result = {}, []
    for t in data["tasks"]:
        start = max((ends[k] for k in t["depends"]), default=0)
        ends[t["id"]] = start + t["days"]
        result.append([t["id"], work[start], work[ends[t["id"]] - 1]])
    return result


def pocket(kind, data):
    if kind == "latency":
        try:
            study = assess(dict(title="Route review", metric="Latency", unit="ms",
                                question="Which routes slowed down?", runs=data))
        except ValueError:
            return "reject"
        return [[r["id"], r["after"] - r["before"]] for r in study["rows"]]
    if kind in {"citation", "rate"}:
        sources, claim = data
        row, = audit(sources, [claim])
        if kind == "rate":
            return row["rate_status"]
        if row["start"] is None:
            return [row["status"]]
        page = next(p for p in sources[0]["pages"] if p["page"] == row["page"])
        return [row["status"], row["page"], row["start"], page["text"][row["start"]:row["end"]]]
    return sorted([t["id"], t["start"], t["finish"]] for t in schedule(data)["tasks"])


def complete(kind, result, answer):
    if kind == "rate":
        return result in ("consistent", "mismatch")
    if answer == "reject" or result == "reject":
        return result == answer
    if kind == "citation":
        return len(result) == len(answer)
    return sorted(r[0] for r in result) == sorted(r[0] for r in answer)


def run():
    tasks = list(cases())
    output = {"case_count": len(tasks), "provider_calls": 0, "provider_charge_usd": 0,
              "timed_repetitions": 31, "methods": {},
              "scope": "Synthetic method comparison. No model calls. Two explicit rate checks."}
    for method in (baseline, pocket):
        results = []
        for kind, name, data, expected in tasks:
            actual = method(kind, data)
            results.append(dict(task=kind, case=name, inputs=data, expected=expected, actual=actual,
                                complete=complete(kind, actual, expected), correct=actual == expected))
        times = []
        for _ in range(output["timed_repetitions"]):
            start = perf_counter_ns()
            for kind, _, data, _ in tasks:
                method(kind, data)
            times.append(perf_counter_ns() - start)
        # Hand-labelled counterexample. A valid witness can contradict its claim.
        trap = next(r for r in results if r["case"] == "false claim")
        output["methods"][method.__name__] = {
            "correct": sum(r["correct"] for r in results),
            "failed": sum(not r["correct"] for r in results),
            "complete": sum(r["complete"] for r in results),
            "correct_by_task": {k: sum(r["correct"] for r in results if r["task"] == k)
                                for k in ("latency", "citation", "plan", "rate")},
            "false_claim_check": {
                "stated_percent": 80,
                "source_percent": 60,
                "witness_found": len(trap["actual"]) == 4,
                "explicit_rate_check": next(r["actual"] for r in results if r["case"] == "check 80%"),
                "semantic_review": "required",
            },
            "median_batch_ms": statistics.median(times) / 1e6,
            "results": results,
        }
    return output


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2, allow_nan=False))
    sys.exit(int(report["methods"]["pocket"]["failed"] > 0))
