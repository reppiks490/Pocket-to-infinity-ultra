#!/usr/bin/env python3
"""Weekly meta-optimization report: lane yields, rejection/duplicate rates,
receipt gaps, and ledger integrity. Stdlib only, read-only.

Usage: meta_report.py [--json]
Reads ledger.jsonl + run-receipts.jsonl beside this tool's parent dir.
"""
import collections
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
LANES = ["momentum", "mean-reversion", "volatility", "breakout-orb",
         "seasonality-calendar", "carry-macro", "microstructure",
         "options-structures", "statarb-pairs", "ml-signals"]
REJECT_CATS = {
    "duplicate/overlap": r"duplicate|overlap|near-duplicate",
    "near-variant": r"near-variant|variant of|cousin|overlay",
    "paywall/licensing": r"paywall|licens|subscription|proprietary",
    "data-availability": r"data|point-in-time|borrow|queue-position|fill",
    "source-quality": r"source quality|lower-tier|secondary|landing-page",
    "decayed/weak-evidence": r"decayed|reversed|artifact|simulation-only|in-sample",
}


def load(name):
    p = BASE / name
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def main():
    ledger, receipts = load("ledger.jsonl"), load("run-receipts.jsonl")
    lane_counts = collections.Counter(r.get("lane") for r in ledger)
    agg = {lane: dict(runs=0, found=0, accepted=0, rejected=0, duplicates=0) for lane in LANES}
    notes, gaps = [], []
    for r in receipts:
        lane = r.get("lane")
        if lane not in agg:
            gaps.append(f"receipt without lane: {r.get('run')} {r.get('timestamp', r.get('date'))}")
            continue
        if r.get("found") is None:
            gaps.append(f"receipt missing metrics: {lane} {r.get('timestamp', r.get('date'))}")
            continue
        a = agg[lane]
        a["runs"] += 1
        for k in ("found", "accepted", "rejected", "duplicates"):
            a[k] += r.get(k) or 0
        n = r.get("rejected_notes")
        notes += n if isinstance(n, list) else ([n] if isinstance(n, str) else [])
    for lane in LANES:
        if agg[lane]["runs"] == 0:
            gaps.append(f"lane with no metric receipt: {lane} (ledger {lane_counts.get(lane, 0)})")
    cats = {c: sum(bool(re.search(p, n, re.I)) for n in notes) for c, p in REJECT_CATS.items()}
    fps = [r["fingerprint"] for r in ledger]
    urls = collections.Counter(r["source_url"] for r in ledger)
    report = {
        "ledger_total": len(ledger),
        "unique_fingerprints": len(set(fps)),
        "duplicate_source_urls": {u: n for u, n in urls.items() if n > 1},
        "lane_ledger_counts": {lane: lane_counts.get(lane, 0) for lane in LANES},
        "lane_receipt_yields": {
            lane: {**a, "accept_rate": round(a["accepted"] / a["found"], 3) if a["found"] else None,
                   "reject_rate": round(a["rejected"] / a["found"], 3) if a["found"] else None,
                   "duplicate_rate": round(a["duplicates"] / a["found"], 3) if a["found"] else None}
            for lane, a in agg.items()},
        "rejection_note_categories": cats,
        "rejection_notes_total": len(notes),
        "receipt_gaps": gaps,
    }
    if "--json" in sys.argv:
        print(json.dumps(report, indent=2))
        return 0
    print(f"Ledger {report['ledger_total']}/750, unique fingerprints {report['unique_fingerprints']}")
    for lane in LANES:
        a = report["lane_receipt_yields"][lane]
        print(f"{lane:22s} ledger={report['lane_ledger_counts'][lane]:3d}/75 runs={a['runs']} "
              f"found={a['found']} accepted={a['accepted']} rejected={a['rejected']} "
              f"dup={a['duplicates']} accept_rate={a['accept_rate']}")
    print("Rejection categories:", cats, f"({len(notes)} notes, multi-label)")
    print("Duplicate source URLs:", report["duplicate_source_urls"] or "none")
    print("Receipt gaps:", gaps or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
