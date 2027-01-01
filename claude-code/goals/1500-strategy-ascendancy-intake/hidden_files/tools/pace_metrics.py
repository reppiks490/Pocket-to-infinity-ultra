#!/usr/bin/env python3
"""Weekly pace-governance metrics for the ASCENDANCY intake.

Replaces hand-aggregation done in the 2026-12-11 / 12-18 / 12-25
meta-optimizer runs. Reads ledger.jsonl + run-receipts.jsonl + the
condense pass outputs (run tools/condense_pass.py first) and prints
the PACE-PLAN.md weekly metrics plus a stage decision suggestion.
The meta-optimizer still owns the decision; this only computes.

Variant+weed status per ledger row is the UNION of condense
clustering (variant/weeded) and intake adjudication
(ledger distinct=false), because clustering under-merges retail
parameter/filter variants. Canonical yield uses that union too.
"""
import collections
import json
from datetime import date, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
BASELINE_RAW = 727          # 2026-12-24 condense pass
BASELINE_DATE = "2026-12-24"
STAGE1_START = date(2026, 12, 24)


def load_jsonl(name):
    return [json.loads(l) for l in (BASE / name).read_text().splitlines()
            if l.strip()]


def main():
    ledger = load_jsonl("ledger.jsonl")
    receipts = load_jsonl("run-receipts.jsonl")
    reg = json.loads((BASE / "condense/condensed-registry.json").read_text())
    weed = json.loads((BASE / "condense/weed-list.json").read_text())
    tiers = json.loads((BASE / "condense/tiers.json").read_text())["candidates"]
    tier_by_file = {t["file"]: t for t in tiers.values()}

    variant_files = {v["file"] for e in reg["registry"].values()
                     for v in e["variants"]}
    variant_fps = {v["fingerprint"] for e in reg["registry"].values()
                   for v in e["variants"]}
    weed_files = {w["file"] for w in weed["items"] if w.get("file")}
    weed_fps = {w["fingerprint"] for w in weed["items"]}

    def status(r):
        f, fp = r.get("file"), r["fingerprint"]
        if f in variant_files or (not f and fp in variant_fps):
            return "variant"
        if f in weed_files or (not f and fp in weed_fps):
            return "weeded"
        if r.get("distinct") is False:
            return "variant"  # intake-adjudicated, clustering missed it
        return "canonical"

    for r in ledger:
        r["_status"] = status(r)
    counts = collections.Counter(r["_status"] for r in ledger)
    raw = len(ledger)
    assert counts["canonical"] == reg["canonical"], (counts, reg["canonical"])
    assert counts["variant"] == reg["condensed_variants"]
    assert counts["weeded"] == reg["weeded"]

    def vw_rate(rows):
        vw = sum(1 for r in rows if r["_status"] != "canonical")
        return vw, (vw / len(rows) if rows else 0.0)

    rolling300 = ledger[-300:]
    vw300, rate300 = vw_rate(rolling300)
    new = ledger[BASELINE_RAW:]
    vw_new, rate_new = vw_rate(new)
    yield_all = counts["canonical"] / raw
    yield_new = (sum(1 for r in new if r["_status"] == "canonical")
                 / len(new)) if new else 0.0

    lanes = {}
    for lane in sorted({r["lane"] for r in ledger}):
        rows = [r for r in ledger if r["lane"] == lane]
        c = collections.Counter(r["_status"] for r in rows)
        lanes[lane] = {"raw": len(rows), "canonical": c["canonical"],
                       "variant": c["variant"], "weeded": c["weeded"],
                       "variant_plus_weed_rate":
                           round((c["variant"] + c["weeded"]) / len(rows), 4)}

    new_tiers = [tier_by_file[r["file"]] for r in new
                 if r.get("file") in tier_by_file]
    d_low_new = sum(1 for t in new_tiers if t["source_tier"] == "D_low_score")
    unscored_new = sum(1 for t in new_tiers
                       if t["source_tier"].startswith("C_unscored"))

    def rdate(r):
        return str(r.get("timestamp") or r.get("date") or "")[:10]

    today = max((rdate(r) for r in receipts), default=BASELINE_DATE)
    cut7 = (date.fromisoformat(today) - timedelta(days=6)).isoformat()

    def receipt_window(cut):
        rows = [r for r in receipts
                if rdate(r) >= cut and isinstance(r.get("found"), (int, float))]
        found = sum(r["found"] for r in rows)
        acc = sum((r.get("accepted") or r.get("raw_accepted") or 0)
                  for r in rows)
        dup = sum(r.get("duplicates") or 0 for r in rows)
        return {"runs": len(rows), "found": found, "accepted": acc,
                "duplicates": dup,
                "duplicates_per_found": round(dup / found, 4) if found else None,
                "found_per_accepted": round(found / acc, 3) if acc else None,
                "accepted_per_run": round(acc / len(rows), 2) if rows else None}

    win7 = receipt_window(cut7)
    win_base = receipt_window(BASELINE_DATE)
    allowance_failures = [r for r in receipts
                          if any(k in json.dumps(r).lower() for k in
                                 ("allowance exhaust", "quota exhaust",
                                  "rate limit", "429"))]

    days_stage1 = (date.fromisoformat(today) - STAGE1_START).days
    stage2 = {
        "days_at_stage1": days_stage1, "min_days": 14,
        "new_raw_since_baseline": len(new), "min_new_raw": 700,
        "rolling300_variant_plus_weed_rate": round(rate300, 4),
        "max_rolling_rate": 0.075,
        "duplicates_per_found_7d": win7["duplicates_per_found"],
        "max_duplicates_per_found": 0.15,
        "allowance_failures_in_receipts": len(allowance_failures),
        "condense_reconciles": True,
    }
    stage2["eligible"] = (
        days_stage1 >= 14 and len(new) >= 700 and rate300 <= 0.075
        and (win7["duplicates_per_found"] or 1) <= 0.15
        and not allowance_failures)

    if rate300 > 0.10 or yield_all < 0.90:
        decision = "THROTTLE step back one stage"
    elif stage2["eligible"]:
        decision = "ADVANCE to Stage 2 (cap 8->12)"
    else:
        decision = "HOLD Stage 1"
    watch = []
    if rate_new > 0.075:
        watch.append(f"marginal variant+weed since baseline "
                     f"{rate_new:.1%} in 7.5-10% hold band")
    if unscored_new and new_tiers:
        watch.append(f"unscored source share of new "
                     f"{unscored_new}/{len(new_tiers)} "
                     f"({unscored_new/len(new_tiers):.0%}); D_low metric "
                     "is blind for unscored retail bodies")

    out = {
        "as_of_receipt_date": today,
        "counts": {"raw": raw, "canonical": counts["canonical"],
                   "variants": counts["variant"], "weeded": counts["weeded"],
                   "canonical_yield": round(yield_all, 4),
                   "variant_plus_weed_rate": round(1 - yield_all, 4)},
        "rolling_last_300": {"variant_plus_weed": vw300,
                             "rate": round(rate300, 4)},
        "since_baseline_2026_12_24": {
            "new_raw": len(new), "variant_plus_weed": vw_new,
            "rate": round(rate_new, 4),
            "canonical_yield": round(yield_new, 4),
            "d_low_share": round(d_low_new / len(new_tiers), 4)
            if new_tiers else None,
            "unscored_share": round(unscored_new / len(new_tiers), 4)
            if new_tiers else None},
        "receipts_7d": win7, "receipts_since_baseline": win_base,
        "lanes": lanes, "stage2_trigger": stage2,
        "decision_suggestion": decision, "watch": watch,
    }
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
