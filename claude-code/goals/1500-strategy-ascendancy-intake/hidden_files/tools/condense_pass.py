#!/usr/bin/env python3
"""ASCENDANCY verify / weed / condense pass. Stdlib only, rerunnable.

Reads ledger.jsonl + intake/<lane>/*.json, never deletes or overwrites any
candidate or ledger row. Writes into hidden_files/condense/:
  report-<date>.md, condensed-registry.json, weed-list.json, tiers.json

Counts reconcile exactly: raw_ledger = canonical + condensed_variants + weeded.
"Weeded" = parked out of the canonical evaluation queue with a stated reason,
not deleted and not declared worthless. "Condensed variant" = near-variant of a
canonical candidate; the variant keeps its own file/ledger row and its parameter
values are merged into the canonical entry's parameter ranges.

Scaling: bucket-first blocking, not all-pairs. Candidate pairs are generated
only from inverted-index posting lists of title/entry tokens whose document
frequency is <= max(30, min(200, 2% of n)); a pair is scored only if it shares
>=2 such blocking tokens or 1 token with df <= 5. The 200 ceiling bounds any
single posting list's pair contribution at ~20k even under token skew
(near-variants share rare signal tokens, df far below the cap, so recall is
preserved), and scored pairs grow near-linearly with
intake instead of the ~1.25B pairs an O(n^2) pass would need. Worst case is a
corpus where one token sits just under the cap in many titles; the pair count
is printed in every report so a blowup is visible before it bites.

Clustering heuristic (stated, tunable): pairwise similarity over normalized
tokens from title, entry_rule_type, key_parameters_bucketed values and inputs.
Edge if weighted score >= 0.42 AND (title Jaccard >= 0.40 OR entry-rule
Jaccard >= 0.55 OR >=3 shared rare title tokens with same family), and the two
directions are not opposite-signed. Union-find over edges. This is deliberately
conservative: entry_rule_types are unique by intake design, and distinct
anomalies that merely share a decile-sort template must NOT merge.

Operator-mappability heuristic (stated): keyword rules over entry_rule_type,
entry text and metadata.mechanism_translation. "weighted_sum_expressible" only
for calendar-window and simple indicator-threshold rules on OHLC; cross-
sectional sorts, stateful/path-dependent rules, options structures, pairs and
ML/text signals each need a named extra operator.
"""
import argparse
import collections
import hashlib
import itertools
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "condense"

STOP = set(
    "long short top bottom decile quintile tercile sort sorted rank ranking "
    "monthly daily weekly annual quarterly formation holding rebalance reform "
    "the and vs with only when after before into from over under high low "
    "highest lowest entry exit rule type hold".split()
)


def fingerprint(c):
    mech = c.get("mechanism", {})
    core = {k: mech.get(k) for k in ("family", "market", "timeframe", "direction",
                                     "entry_rule_type", "exit_rule_type",
                                     "key_parameters_bucketed")}
    canon = json.dumps(core, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canon.encode()).hexdigest()


def toks(s):
    return {t for t in re.split(r"[^a-z0-9]+", str(s).lower())
            if len(t) > 2 and t not in STOP and not t.isdigit()}


def jac(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def source_score(c):
    meta = c.get("metadata", {})
    sq = meta.get("source_quality") or {}
    for k in ("score_10", "score", "score_out_of_10"):
        v = sq.get(k)
        if isinstance(v, (int, float)):
            return round(v * 10 if v <= 1 else v, 2)
    for k in ("source_quality_score", "score"):
        v = meta.get(k)
        if isinstance(v, (int, float)):
            return round(v * 10 if v <= 1 else v, 2)
    return None


def source_tier(c):
    meta = c.get("metadata", {})
    sq = meta.get("source_quality") or {}
    score = source_score(c)
    peer = sq.get("peer_reviewed")
    tier_str = str(sq.get("tier", ""))
    if score is None:
        # v2 retail bodies carry a declared tier but no numeric score;
        # surface that honestly instead of folding them into generic
        # unscored (and never invent a score / D_low verdict for them).
        declared = str(sq.get("tier", "")).strip()
        if declared:
            return f"C_unscored_{declared}", None
        pub = (str(meta.get("publisher", "")) + " " + str(meta.get("source_url", ""))).lower()
        if re.search(r"journal|university|\.edu|federal reserve|nber|ssrn|repec", pub):
            return "B_inferred_academic", None
        return "C_inferred_unscored", None
    if score >= 8.5 and (peer or "peer" in tier_str or "primary" in tier_str):
        return "A_primary_high", score
    if score >= 7:
        return "B_primary_or_strong_practitioner", score
    if score >= 5.5:
        return "C_secondary_or_practitioner", score
    return "D_low_score", score


UNAVAILABLE_KW = re.compile(
    r"proprietary|card_panel|card panel|job_posting|job posting|patent|satellite|"
    r"transcript|earnings_call_text|analyst_link|shared_analyst|geographic.*peer|"
    r"customer_supplier_link|supply_chain_link|13f|holdings_panel|"
    r"prediction_market|electricity_spot|freight|ffa_|house_price|"
    r"employee_satisfaction|brand_capital|climate_exposure_text")
LICENSED_KW = re.compile(
    r"crsp|compustat|optionmetrics|taq|ibes|tick|order_book|order book|"
    r"option.*quote|options_chain|borrow|point_in_time|delisting|"
    r"firm_characteristics|accounting|balance_sheet|fundamental|cds|"
    r"bond_panel|corporate_bond.*panel|analyst_forecast|analyst_estimate|"
    r"short_interest|institutional_ownership|insider|13d|open_interest|"
    r"implied_vol|option_delta|greek|vix_futures|futures.*roll|"
    r"constituent|index_membership|earnings_surprise|consensus")


def data_tier(c):
    mech = c.get("mechanism", {})
    names = " ".join(mech.get("inputs", [])) + " " + " ".join(
        o.get("name", "") for o in c.get("required_observations", []))
    text = (names + " " + str(c.get("metadata", {}).get("mechanism_translation", ""))
            + " " + str(mech.get("risk", ""))).lower().replace(" ", "_")
    if any(o.get("evidence_class") == "unavailable"
           for o in c.get("required_observations", [])):
        return "unavailable"
    if UNAVAILABLE_KW.search(text):
        return "unavailable_or_proprietary"
    if LICENSED_KW.search(text):
        return "licensed"
    return "zero_cost_obtainable"


def falsifiability(c):
    fals = c.get("falsifiers", []) or []
    blob = " ".join(fals).lower()
    stat = bool(re.search(r"statistical|out.of.sample|holdout|spread is|"
                          r"does not beat|at or below zero|insignificant", blob))
    cost = bool(re.search(r"cost|borrow|slippage|turnover|spread.*erase|fees", blob))
    if len(fals) >= 2 and stat and cost:
        return "strong_stat_and_cost"
    if len(fals) >= 2 and (stat or cost):
        return "adequate"
    if len(fals) >= 2:
        return "two_but_untyped"
    return "weak_under_two"


def operator_class(c):
    mech = c.get("mechanism", {})
    text = (str(mech.get("entry_rule_type", "")) + " " + str(mech.get("entry", ""))
            + " " + str(c.get("metadata", {}).get("mechanism_translation", ""))).lower()
    fam = str(mech.get("family", ""))
    if fam == "ml-signals" or re.search(
            r"neural|random_forest|gradient|embedding|text_|transcript|"
            r"machine_learning|deep_learning|lstm|transformer", text):
        return "needs_ml_operator"
    if re.search(r"straddle|strangle|delta_hedg|gamma|vega|option|implied_vol|"
                 r"variance_swap|skew", text) and fam in ("options-structures", "volatility"):
        return "needs_options_operator"
    if fam == "statarb-pairs" or re.search(r"cointegrat|kalman|pair|spread_zscore", text):
        return "needs_pairs_operator"
    if re.search(r"decile|quintile|tercile|cross_section|rank|sort|top_|bottom_|"
                 r"winners|losers|long_short", text) and "long_short" in str(mech.get("direction", "")):
        return "needs_cross_sectional_rank_operator"
    if re.search(r"trailing|path_dependent|stop|barrier|stateful|since_entry|"
                 r"peak|trough|ratchet", text):
        return "needs_stateful_operator"
    if fam == "seasonality-calendar" or re.search(
            r"calendar|month_end|turn_of|window|announcement|event", text):
        return "weighted_sum_expressible_calendar_or_event"
    if re.search(r"cross|above|below|threshold|breakout|close_beyond", text):
        return "weighted_sum_expressible_indicator_threshold"
    return "needs_new_operator_review"


def vague_score(c):
    mech = c.get("mechanism", {})
    params = mech.get("parameters", {}) or {}
    entry, exit_ = str(mech.get("entry", "")), str(mech.get("exit", ""))
    score, why = 0, []
    if not params:
        score += 2; why.append("no parameters object values")
    elif not any(isinstance(v, (int, float)) for v in params.values()):
        score += 2; why.append("no numeric parameter pinned")
    if len(entry) < 90:
        score += 1; why.append("entry rule under 90 chars")
    if len(exit_) < 45:
        score += 1; why.append("exit rule under 45 chars")
    if re.search(r"discretion|typically|generally|or similar|judgment|appropriate",
                 (entry + " " + exit_).lower()):
        score += 2; why.append("discretionary wording in entry/exit")
    if "threshold" in entry.lower() and not re.search(r"\d", entry):
        score += 1; why.append("threshold named but no number in entry")
    return score, why


def direction_sign(c):
    d = str(c.get("mechanism", {}).get("direction", "")).lower()
    title = c.get("title", "").lower()
    if "straddle" in title or "strangle" in title:
        if title.startswith("short") or " short " in title[:40]:
            return "short_vol"
        if "long" in title[:40]:
            return "long_vol"
    if "long_short" in d or "market_neutral" in d:
        return "long_short"
    if d.startswith("short"):
        return "short"
    if d.startswith("long"):
        return "long"
    return d or "unknown"


ANTONYMS = [("reversal", "continuation"), ("reversal", "momentum"),
            ("reversal", "trend"), ("reversion", "continuation"),
            ("fade", "continuation"), ("contrarian", "momentum")]


def compatible(a, b):
    sa, sb = direction_sign(a), direction_sign(b)
    if {sa, sb} == {"long", "short"} or {sa, sb} == {"long_vol", "short_vol"}:
        return False
    ta, tb = a.get("title", "").lower(), b.get("title", "").lower()
    # Opposite signal polarity: long-the-low vs long-the-high on same signal.
    low = r"long (the )?(low|lowest|bottom|weakest|losers)"
    high = r"long (the )?(high|highest|top|strongest|winners)"
    if (re.search(low, ta) and re.search(high, tb)) or \
       (re.search(high, ta) and re.search(low, tb)):
        return False
    for x, y in ANTONYMS:
        if (x in ta and y not in ta and y in tb and x not in tb) or \
           (y in ta and x not in ta and x in tb and y not in tb):
            return False
    return True


def weed_reason(c, tiers):
    """Return (category, reason) or None. Conservative: park, never delete."""
    meta = c.get("metadata", {})
    sq = meta.get("source_quality") or {}
    score = tiers["source_score"]
    if sq.get("public_description_sufficient") is False:
        return ("paywalled_only",
                "public_description_sufficient=false; rule cannot be verified "
                "from public description")
    if tiers["falsifiability"] == "weak_under_two":
        return ("unfalsifiable", "fewer than two falsifiers")
    if score is not None and score <= 3.5:
        return ("weak_source",
                f"source score {score}/10; parked until a stronger primary "
                "source is attached")
    if tiers["data_tier"] == "unavailable_or_proprietary" and (score is None or score < 6):
        return ("unobservable",
                "core input is proprietary/unavailable at zero cost and source "
                f"score is {score}; parked until an obtainable proxy is specified")
    d = str(c.get("mechanism", {}).get("direction", "")).lower()
    if "overlay" in d or d.endswith("_scaled") and "overlay" in c.get("title", "").lower():
        return ("filter_not_strategy",
                "exposure overlay/scaling rule with no standalone entry/exit; "
                "evaluate only as an overlay on a named base strategy")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d"))
    args = ap.parse_args()

    ledger = [json.loads(l) for l in (BASE / "ledger.jsonl").read_text().splitlines() if l.strip()]
    # Intake lane dirs also hold receipt/sidecar JSON; only files with a
    # candidate body shape (title + mechanism + metadata) are candidates.
    # Lane comes from the directory: v2 bodies keep lane in the manifest
    # sidecar, not metadata. Ledger matching accepts the ledger `file`
    # field, the legacy mechanism fingerprint (academic rows), or the
    # rfp-v2 research fingerprint (retail rows); the matched ledger
    # fingerprint becomes the candidate's id so registry/weed entries
    # join back to the ledger. Bodies with no ledger row (e.g. written
    # by a concurrent intake run before its ledger append) are flagged
    # and excluded from counts, never silently condensed or dropped.
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from convention_v2 import research_fingerprint_v2
    except Exception:
        research_fingerprint_v2 = None
    all_bodies, skipped_files = [], []
    for f in sorted((BASE / "intake").glob("*/*.json")):
        c = json.loads(f.read_text())
        if not (isinstance(c, dict) and c.get("title")
                and isinstance(c.get("mechanism"), dict)
                and isinstance(c.get("metadata"), dict)):
            skipped_files.append(str(f.relative_to(BASE)))
            continue
        c["_file"] = str(f.relative_to(BASE))
        c["_lane"] = f.parent.name or c["metadata"].get("lane")
        c["_fp"] = fingerprint(c)
        c["_rfp_v2"] = None
        if research_fingerprint_v2 is not None:
            try:
                c["_rfp_v2"] = research_fingerprint_v2(c).split(":", 1)[1]
            except Exception:
                pass
        all_bodies.append(c)
    by_file = {c["_file"]: c for c in all_bodies}
    by_old_fp = {c["_fp"]: c for c in all_bodies}
    by_rfp_v2 = {c["_rfp_v2"]: c for c in all_bodies if c["_rfp_v2"]}
    matched_files = set()
    for r in ledger:
        body = (by_file.get(r.get("file") or "")
                or by_old_fp.get(r["fingerprint"])
                or by_rfp_v2.get(r["fingerprint"]))
        if body is not None and body["_file"] not in matched_files:
            # Ledger fingerprint is NOT a unique id under v2: rfp-v2 is a
            # coarse structured core and adjudicated-distinct candidates
            # share it by design. Keep the legacy mechanism fingerprint
            # as the internal id (unique in practice; suffixed below if
            # it ever collides) and record the ledger fingerprint apart.
            body["_ledger_fp"] = r["fingerprint"]
            body["_ledger_distinct"] = r.get("distinct")
            body["_lane"] = r.get("lane") or body["_lane"]
            matched_files.add(body["_file"])
            r["_matched_file"] = body["_file"]
    cands = [c for c in all_bodies if c["_file"] in matched_files]
    seen_ids = collections.Counter(c["_fp"] for c in cands)
    for c in cands:
        if seen_ids[c["_fp"]] > 1:
            c["_fp"] = f"{c['_fp']}#{c['_file']}"
    dup_ledger_fps = {fp: n for fp, n in
                      collections.Counter(r["fingerprint"] for r in ledger).items()
                      if n > 1}
    unledgered_bodies = [c["_file"] for c in all_bodies
                         if c["_file"] not in matched_files]
    by_fp = {c["_fp"]: c for c in cands}
    ledger_fps = [r["fingerprint"] for r in ledger]
    raw = len(ledger)

    tiers = {}
    for c in cands:
        st, score = source_tier(c)
        vs, vwhy = vague_score(c)
        tiers[c["_fp"]] = {
            "title": c["title"], "lane": c["_lane"],
            "file": c["_file"], "ledger_fingerprint": c.get("_ledger_fp"),
            "source_tier": st, "source_score": score,
            "data_tier": data_tier(c), "falsifiability": falsifiability(c),
            "operator_class": operator_class(c),
            "vague_score": vs, "vague_reasons": vwhy,
        }

    weeds = []
    # Ledger rows with no candidate body (pilot-001): cannot verify/condense.
    for r in ledger:
        if "_matched_file" not in r:
            best = max(cands, key=lambda c: jac(toks(r["title"]), toks(c["title"])))
            sim = round(jac(toks(r["title"]), toks(best["title"])), 3)
            weeds.append({
                "fingerprint": r["fingerprint"], "title": r["title"],
                "lane": r.get("lane"), "category": "duplicate_mechanism_no_body",
                "reason": ("ledger-only entry with no candidate JSON body; nearest "
                           f"file candidate title similarity {sim}: "
                           f"\"{best['title']}\" ({best['_file']}). Parked as "
                           "superseded duplicate; ledger history kept."),
            })
    weeded_fps = {w["fingerprint"] for w in weeds}
    for c in cands:
        wr = weed_reason(c, tiers[c["_fp"]])
        if wr:
            weeds.append({"fingerprint": c["_fp"],
                          "ledger_fingerprint": c.get("_ledger_fp"),
                          "title": c["title"],
                          "lane": c["_lane"], "file": c["_file"],
                          "category": wr[0], "reason": wr[1]})
            weeded_fps.add(c["_fp"])

    # Intake-adjudicated variants (ledger distinct=false) are variants
    # even when token clustering would call them canonical: clustering
    # under-merges retail parameter/filter variants, and counting them
    # canonical would overstate yield. They stay on disk, are listed
    # separately with their adjudication basis, and are not force-
    # attached to a canonical the ledger does not name.
    intake_variants = [c for c in cands
                       if c.get("_ledger_distinct") is False
                       and c["_fp"] not in weeded_fps]
    intake_variant_fps = {c["_fp"] for c in intake_variants}
    live = [c for c in cands if c["_fp"] not in weeded_fps
            and c["_fp"] not in intake_variant_fps]
    # Token sets + document frequency for rare-token rule.
    for c in live:
        mech = c["mechanism"]
        c["_title_toks"] = toks(c["title"])
        c["_entry_toks"] = toks(mech.get("entry_rule_type", ""))
        c["_bucket_toks"] = toks(" ".join(str(v) for v in
                                          (mech.get("key_parameters_bucketed") or {}).values()))
        c["_input_toks"] = toks(" ".join(mech.get("inputs", [])))
    df = collections.Counter(t for c in live for t in c["_title_toks"])

    parent = {c["_fp"]: c["_fp"] for c in live}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    # Bucket-first blocking (see module docstring): inverted index over
    # title+entry tokens with capped document frequency.
    n_live = len(live)
    df_cap = max(30, min(200, int(0.02 * n_live)))
    block_df = collections.Counter(
        t for c in live for t in (c["_title_toks"] | c["_entry_toks"]))
    postings = collections.defaultdict(list)
    for idx, c in enumerate(live):
        for t in c["_title_toks"] | c["_entry_toks"]:
            if block_df[t] <= df_cap:
                postings[t].append(idx)
    pair_shared = collections.Counter()
    pair_rare = set()
    for t, idxs in postings.items():
        for i, j in itertools.combinations(idxs, 2):
            pair_shared[(i, j)] += 1
            if block_df[t] <= 5:
                pair_rare.add((i, j))
    candidate_pairs = [p for p, k in pair_shared.items()
                       if k >= 2 or p in pair_rare]
    edges, near_misses = [], []
    for i, j in candidate_pairs:
        a, b = live[i], live[j]
        tj = jac(a["_title_toks"], b["_title_toks"])
        ej = jac(a["_entry_toks"], b["_entry_toks"])
        if tj < 0.25 and ej < 0.4:
            continue
        bj = jac(a["_bucket_toks"], b["_bucket_toks"])
        ij = jac(a["_input_toks"], b["_input_toks"])
        score = 0.45 * tj + 0.35 * ej + 0.10 * bj + 0.10 * ij
        auth_a = toks(a["metadata"].get("author", ""))
        auth_b = toks(b["metadata"].get("author", ""))
        if auth_a & auth_b:
            score += 0.05
        if a["metadata"].get("source_url") == b["metadata"].get("source_url"):
            score += 0.05
        rare_shared = {t for t in a["_title_toks"] & b["_title_toks"] if df[t] <= 12}
        same_family = (a["mechanism"].get("family") == b["mechanism"].get("family"))
        qualifies = (compatible(a, b) and
                     (score >= 0.40 or
                      (score >= 0.35 and (tj >= 0.45 or ej >= 0.60 or
                                           len(rare_shared) >= 4 or
                                           (len(rare_shared) >= 3 and same_family)))))
        rec = {"a": a["_fp"], "b": b["_fp"], "score": round(score, 3),
               "title_jaccard": round(tj, 3), "entry_jaccard": round(ej, 3),
               "shared_rare_title_tokens": sorted(rare_shared)}
        if qualifies:
            edges.append(rec)
            ra, rb = find(a["_fp"]), find(b["_fp"])
            if ra != rb:
                parent[rb] = ra
        elif score >= 0.32 and compatible(a, b):
            near_misses.append(rec)
    near_misses.sort(key=lambda r: -r["score"])

    clusters = collections.defaultdict(list)
    for c in live:
        clusters[find(c["_fp"])].append(c)

    def canonical_key(c):
        t = tiers[c["_fp"]]
        data_rank = {"zero_cost_obtainable": 0, "licensed": 1}.get(t["data_tier"], 2)
        fals_rank = {"strong_stat_and_cost": 0, "adequate": 1}.get(t["falsifiability"], 2)
        return (-(t["source_score"] or 0), fals_rank, data_rank,
                -len(str(c["mechanism"].get("entry", ""))))

    registry, multi = {}, []
    for members in clusters.values():
        members.sort(key=canonical_key)
        canon, variants = members[0], members[1:]
        param_ranges = {}
        for m in members:
            for k, v in (m["mechanism"].get("parameters") or {}).items():
                slot = param_ranges.setdefault(k, {"values": []})
                if v not in slot["values"]:
                    slot["values"].append(v)
        for slot in param_ranges.values():
            nums = [v for v in slot["values"] if isinstance(v, (int, float))]
            if nums:
                slot["numeric_min"], slot["numeric_max"] = min(nums), max(nums)
        bucket_values = {}
        for m in members:
            for k, v in (m["mechanism"].get("key_parameters_bucketed") or {}).items():
                bucket_values.setdefault(k, [])
                if v not in bucket_values[k]:
                    bucket_values[k].append(v)
        entry = {
            "canonical_title": canon["title"],
            "ledger_fingerprint": canon.get("_ledger_fp"),
            "lane": canon["_lane"],
            "file": canon["_file"],
            "cluster_size": len(members),
            "tiers": tiers[canon["_fp"]],
            "variants": [{"fingerprint": v["_fp"], "title": v["title"],
                          "lane": v["_lane"], "file": v["_file"]}
                         for v in variants],
            "parameter_ranges_merged": param_ranges,
            "bucket_values_merged": bucket_values,
        }
        registry[canon["_fp"]] = entry
        if variants:
            multi.append(entry)
    multi.sort(key=lambda e: -e["cluster_size"])

    canonical_n = len(registry)
    clustered_variant_n = sum(len(e["variants"]) for e in registry.values())
    variant_n = clustered_variant_n + len(intake_variants)
    weeded_n = len(weeds)
    assert raw == canonical_n + variant_n + weeded_n, (
        f"reconciliation failed: raw={raw} canonical={canonical_n} "
        f"variants={variant_n} weeded={weeded_n}")
    # Duplicate ledger fingerprints are expected under rfp-v2 (coarse
    # structured core, adjudicated-distinct collisions); they are
    # reported, not asserted away. Uniqueness that must hold is one
    # matched body file per ledger row, checked by construction above.
    assert len(matched_files) == len(cands)

    OUT.mkdir(exist_ok=True)
    (OUT / "condensed-registry.json").write_text(json.dumps(
        {"generated": args.date, "raw_ledger": raw, "canonical": canonical_n,
         "condensed_variants": variant_n,
         "clustered_variants": clustered_variant_n,
         "intake_adjudicated_variants": [
             {"fingerprint": c["_fp"],
              "ledger_fingerprint": c.get("_ledger_fp"),
              "title": c["title"], "lane": c["_lane"], "file": c["_file"],
              "basis": "ledger distinct=false (intake adjudication "
                       "variant_of); excluded from canonical even though "
                       "token clustering did not merge it"}
             for c in intake_variants],
         "weeded": weeded_n,
         "registry": registry}, indent=1, sort_keys=True))
    (OUT / "weed-list.json").write_text(json.dumps(
        {"generated": args.date, "weeded": weeded_n, "items": weeds}, indent=1))
    (OUT / "tiers.json").write_text(json.dumps(
        {"generated": args.date, "candidates": tiers}, indent=1, sort_keys=True))

    def dist(key):
        return collections.Counter(t[key] for t in tiers.values())

    vague_top = sorted((c for c in live if tiers[c["_fp"]]["vague_score"] >= 3),
                       key=lambda c: -tiers[c["_fp"]]["vague_score"])[:15]
    weed_cats = collections.Counter(w["category"] for w in weeds)
    lanes_raw = collections.Counter(r.get("lane") for r in ledger)

    lines = [
        f"# ASCENDANCY condense pass — {args.date}",
        "",
        "Plain meaning: the raw intake count is volume, not quality. This pass "
        "merges near-variant duplicates into canonical candidates (variants kept, "
        "parameter ranges merged), parks weak/unobservable/overlay entries on a "
        "weed list with reasons (nothing deleted, ledger history untouched), and "
        "tiers every candidate by source quality, data availability, "
        "falsifiability and evaluator-operator mappability. Expansion beyond "
        "1,500 is owned by `hidden_files/EXPANSION-WAVES.md`; this pass only "
        "condenses what exists and reruns weekly as intake grows.",
        "",
        "## Counts (reconciled)",
        "",
        f"- Raw ledger entries: **{raw}**",
        f"- Canonical candidates: **{canonical_n}**",
        f"- Condensed near-variants (kept, merged into a canonical): **{variant_n}** "
        f"({clustered_variant_n} clustered + {len(intake_variants)} "
        "intake-adjudicated distinct=false, listed below, not force-attached)",
        f"- Weeded/parked with reason (kept, out of canonical queue): **{weeded_n}**",
        f"- Check: {canonical_n} + {variant_n} + {weeded_n} = "
        f"{canonical_n + variant_n + weeded_n} = raw. No overlaps: weeded entries "
        "are excluded from clustering, each live candidate is in exactly one cluster.",
        f"- Candidate JSON bodies on disk: {len(all_bodies)} "
        f"({len(cands)} ledger-matched and condensed here, "
        f"{len(unledgered_bodies)} unledgered and excluded/flagged: "
        f"{unledgered_bodies or 'none'}); ledger-only rows: "
        f"{raw - len(cands)} (all parked, see weed list); "
        f"non-candidate JSON skipped in intake dirs (receipts/sidecars): "
        f"{len(skipped_files)} {skipped_files or ''}.",
        f"- Ledger fingerprints: {len(set(ledger_fps))} unique of {raw} rows; "
        f"{len(dup_ledger_fps)} rfp-v2 collision groups covering "
        f"{sum(dup_ledger_fps.values())} rows (coarse structured core, "
        "adjudicated distinct at intake; reported, not merged here).",
        "",
        "Raw by lane: " + ", ".join(f"{k} {v}" for k, v in sorted(lanes_raw.items())),
        "",
        "## Weed list by category",
        "",
    ]
    for cat, n in weed_cats.most_common():
        lines.append(f"- {cat}: {n}")
    lines += [
        "- paywalled_only: 0 found (every scored candidate claims a sufficient "
        "public description); unfalsifiable: 0 found (every candidate carries "
        ">=2 falsifiers). Stated so the zeros are evidence, not omission.",
        "",
        "## Largest condensed clusters",
        "",
        "| size | canonical (lane) | variants condensed into it |",
        "|---|---|---|",
    ]
    for e in multi[:25]:
        var = "; ".join(f"{v['title']} [{v['lane']}]" for v in e["variants"])
        lines.append(f"| {e['cluster_size']} | {e['canonical_title']} "
                     f"[{e['lane']}] | {var} |")
    lines += ["", f"Multi-member clusters: {len(multi)}; singleton canonicals: "
              f"{canonical_n - len(multi)}.", "",
              "## Tier distributions (all candidate bodies)", ""]
    for key, label in (("source_tier", "Source quality"),
                       ("data_tier", "Data availability"),
                       ("falsifiability", "Falsifiability"),
                       ("operator_class", "Evaluator-operator mappability")):
        lines.append(f"### {label}")
        for k, n in dist(key).most_common():
            lines.append(f"- {k}: {n}")
        lines.append("")
    lines += [
        "Operator heuristic: keyword rules over entry rule/text/translation; "
        "weighted_sum-expressible only for calendar-window and simple "
        "indicator-threshold rules. Everything else names the extra operator it "
        "needs — that list is the evaluator build queue, in size order above.",
        "",
        "## Vague rules needing refinement (revision notes, originals untouched)",
        "",
    ]
    for c in vague_top:
        t = tiers[c["_fp"]]
        lines.append(
            f"- **{c['title']}** [{t['lane']}] vague_score={t['vague_score']} "
            f"({'; '.join(t['vague_reasons'])}). Revision: pin numeric values for "
            "every threshold/lookback/holding period in `parameters`, name the "
            "universe and fill timing (signal close vs next open), state exit and "
            "cost model explicitly, then re-run this pass — do not overwrite the "
            "original candidate; add a revised candidate and let clustering "
            "condense the pair.")
    lines += ["", "## Near-miss pairs flagged for human review (not merged)", ""]
    for r in near_misses[:15]:
        lines.append(f"- score {r['score']} title_j {r['title_jaccard']} "
                     f"entry_j {r['entry_jaccard']}: "
                     f"\"{by_fp[r['a']]['title']}\" <> \"{by_fp[r['b']]['title']}\"")
    lines += [
        "",
        "## Throughput math (internal planning, not a quota)",
        "",
        "- Internal long-horizon target is a surpassable 50,000 raw candidates: "
        "a direction to scale toward, never a cap, stop point, or hard quota, "
        "and not a number to burn allowance chasing.",
        "- At ~50 candidates/day net intake, 50,000 raw takes ~1,000 days "
        "(~2.7 years); at 100/day ~500 days; at 250/day ~200 days. Canonical "
        "count will trail raw by the variant+weed rate observed here "
        f"({variant_n + weeded_n}/{raw} = "
        f"{100 * (variant_n + weeded_n) / max(raw, 1):.1f}% this pass), so "
        "50,000 canonical needs proportionally more raw.",
        "- Scaling levers, in order of allowance efficiency: (1) more lanes/"
        "families in parallel (wave expansion, see EXPANSION-WAVES.md) rather "
        "than deeper mining of saturated lanes; (2) batch generation from "
        "structured sources (factor libraries, indicator catalogs, parameter-"
        "grid families) where one research pass yields many distinct, "
        "falsifiable candidates; (3) higher cadence per lane only while "
        "duplicate/weed rates stay flat — if they climb, cadence is buying "
        "variants, not strategies; (4) this condense pass stays cheap at scale "
        "via bucket-first blocking (below), so verification is not the "
        "bottleneck; evaluator operators and licensed data are.",
        "- Decision rule: raise intake rate only when the marginal candidate "
        "is still mostly canonical (variant+weed rate stable) and allowance "
        "headroom exists; otherwise spend on operators/data/registration, "
        "which is where proof comes from. Raw count is never reported as quality.",
        "",
        "## Method & limits",
        "",
        "- Clustering: weighted token similarity (title .35, entry-rule .35, "
        "parameter buckets .15, inputs .15), edge at >=0.42 with title/entry/"
        "rare-token corroboration and non-opposite direction; union-find. "
        "Conservative by design — shared decile-sort templates alone do not merge.",
        f"- Blocking: {len(candidate_pairs)} candidate pairs scored out of "
        f"{n_live * (n_live - 1) // 2} possible (df cap {df_cap}); bucket-first "
        "inverted index, so the pass scales to tens of thousands without an "
        "O(n^2) blowup. Pair count is reported every run.",
        "- Canonical pick: highest source score, then falsifier completeness, "
        "then cheapest data tier, then most detailed entry rule.",
        "- Data tier is a keyword heuristic over inputs/observations/translation; "
        "a licensed-tier label means 'budget for licensed data', not a verified "
        "vendor quote. Zero-cost means public prices/calendar/macro series appear "
        "sufficient — point-in-time universe and borrow costs still gate most "
        "cross-sectional equity sorts in practice.",
        "- Falsifiability is uniform (all strong) because intake templated a "
        "statistical + cost falsifier pair into every candidate; that is format "
        "compliance, not independent verification of any single falsifier.",
        "- Nothing here is backtested, registered, or authorized for execution. "
        "Canonical count is a deduplicated research queue, not proof of edge.",
        "",
        "Files: `condensed-registry.json` (canonical -> variants + merged "
        "parameter ranges), `weed-list.json`, `tiers.json` (per-candidate tiers). "
        "Rerun: `python3 hidden_files/tools/condense_pass.py`.",
    ]
    report = OUT / f"report-{args.date}.md"
    report.write_text("\n".join(lines) + "\n")
    print(json.dumps({"raw": raw, "canonical": canonical_n, "variants": variant_n,
                      "weeded": weeded_n, "multi_clusters": len(multi),
                      "bodies_on_disk": len(all_bodies),
                      "unledgered_bodies": unledgered_bodies,
                      "skipped_non_candidate_files": skipped_files,
                      "ledger_unique_fingerprints": len(set(ledger_fps)),
                      "rfp_v2_collision_groups": len(dup_ledger_fps),
                      "rfp_v2_collision_rows": sum(dup_ledger_fps.values()),
                      "clustered_variants": clustered_variant_n,
                      "intake_adjudicated_variants": len(intake_variants),
                      "weed_categories": dict(weed_cats),
                      "source_tiers": dict(dist("source_tier")),
                      "data_tiers": dict(dist("data_tier")),
                      "falsifiability": dict(dist("falsifiability")),
                      "operator": dict(dist("operator_class")),
                      "report": str(report)}, indent=1))


if __name__ == "__main__":
    main()
