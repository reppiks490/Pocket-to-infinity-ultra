#!/usr/bin/env python3
"""ASCENDANCY intake tooling: fingerprint, candidate validation, ledger counts.

Stdlib only. Used by the 10 strategy-intake schedulers.
Usage:
  intake_tools.py fingerprint candidate.json
  intake_tools.py validate candidate.json [more.json ...]
  intake_tools.py counts [ledger.jsonl]
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
LEDGER = BASE / "ledger.jsonl"
ORIGINS = {"native_residual", "native_subsystem", "foreign_lens", "public_research",
           "generated_math", "architecture_mutation", "dreamstate", "human", "hybrid"}
EVIDENCE = {"observed", "derived", "reconstructed", "inferred", "unavailable"}
SHA40 = re.compile(r"^[0-9a-f]{40}$")


def fingerprint(candidate: dict) -> str:
    mech = candidate.get("mechanism", {}) if isinstance(candidate, dict) else {}
    core = {k: mech.get(k) for k in
            ("family", "market", "timeframe", "direction", "entry_rule_type",
             "exit_rule_type", "key_parameters_bucketed")}
    canon = json.dumps(core, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canon.encode()).hexdigest()


def validate(c: dict) -> list[str]:
    errs = []
    if c.get("origin") not in ORIGINS:
        errs.append(f"origin must be one of {sorted(ORIGINS)}")
    if not isinstance(c.get("source_repo"), str) or not c["source_repo"].strip():
        errs.append("source_repo required")
    if not SHA40.match(str(c.get("source_commit", ""))):
        errs.append("source_commit must be exact 40-char lowercase hex SHA")
    for field, cap in (("title", 240), ("hypothesis", 4000)):
        v = c.get(field)
        if not isinstance(v, str) or not v.strip() or len(v) > cap:
            errs.append(f"{field} required, <= {cap} chars")
    for field in ("mechanism", "expected_advantage"):
        if not isinstance(c.get(field), dict) or not c[field]:
            errs.append(f"{field} must be a non-empty object")
    obs = c.get("required_observations")
    if not isinstance(obs, list) or not obs:
        errs.append("required_observations must be a non-empty list")
    else:
        names = [o.get("name") for o in obs if isinstance(o, dict)]
        if len(names) != len(set(names)):
            errs.append("required_observations names must be unique")
        for o in obs:
            if not isinstance(o, dict) or o.get("evidence_class") not in EVIDENCE:
                errs.append("each observation needs evidence_class in "
                            f"{sorted(EVIDENCE)}")
                break
            # Convention v2 (B4): unavailable/needs_evidence is a valid,
            # registrable state that blocks evaluation — never a validation
            # error. The old error incentivized laundering licensed/PIT
            # data into "observed". See CONVENTION-V2.md §6.
    fals = c.get("falsifiers")
    if not isinstance(fals, list) or not fals or not all(
            isinstance(f, str) and f.strip() for f in fals):
        errs.append("falsifiers must be a non-empty list of strings")
    contract = c.get("evaluation_contract", {})
    if contract.get("protected_holdout_required") is not True:
        errs.append("evaluation_contract.protected_holdout_required must be true")
    if not contract.get("objectives"):
        errs.append("evaluation_contract.objectives required")
    budget = c.get("resource_budget", {})
    for k in ("max_evaluations", "max_wall_seconds", "max_cost_units"):
        if not isinstance(budget.get(k), (int, float)):
            errs.append(f"resource_budget.{k} must be numeric")
    for k in ("execution_authorized", "production_decision_authorized",
              "broker_authority"):
        if c.get(k):
            errs.append(f"{k} must be absent or false (authority escalation)")
    meta = c.get("metadata", {})
    if c.get("origin") == "public_research":
        for k in ("source_url", "retrieved_at", "ingested_by", "lane"):
            if not meta.get(k):
                errs.append(f"metadata.{k} required for public_research")
    return errs


def load_ledger(path: Path = LEDGER) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "fingerprint":
        c = json.loads(Path(argv[2]).read_text())
        print(fingerprint(c))
        return 0
    if cmd == "validate":
        rows = load_ledger()
        known = {r.get("fingerprint") for r in rows}
        # Meta-optimizer 2026-12-18: duplicate/overlap is the top rejection
        # driver and 14 source URLs were ledgered 2-3x. Same URL can host
        # distinct strategies, so this warns (cross-lane check required)
        # rather than failing validation.
        def norm_url(u):
            return str(u or "").strip().lower().rstrip("/")
        known_urls = {norm_url(r.get("source_url")) for r in rows} - {""}
        seen_fp, seen_url = set(), set()
        bad = 0
        for name in argv[2:]:
            c = json.loads(Path(name).read_text())
            errs, warns = validate(c), []
            fp = fingerprint(c)
            if fp in known:
                errs.append(f"duplicate fingerprint already in ledger: {fp[:12]}")
            if fp in seen_fp:
                errs.append(f"duplicate fingerprint within this batch: {fp[:12]}")
            url = norm_url((c.get("metadata") or {}).get("source_url"))
            if url and url in known_urls:
                warns.append("source_url already in ledger — verify distinct "
                             "mechanism vs existing entry before ledgering")
            if url and url in seen_url:
                warns.append("source_url repeated within this batch — verify "
                             "distinct mechanisms")
            seen_fp.add(fp)
            if url:
                seen_url.add(url)
            status = "OK " if not errs else "BAD"
            print(f"{status} {name} fp={fp[:12]}")
            for e in errs:
                print(f"    - {e}")
            for w in warns:
                print(f"    ! WARN {w}")
            bad += bool(errs)
        return 1 if bad else 0
    if cmd == "counts":
        rows = load_ledger(Path(argv[2]) if len(argv) > 2 else LEDGER)
        by_lane = Counter(r.get("lane", "?") for r in rows)
        by_agent = Counter(r.get("ingested_by", "?") for r in rows)
        print(f"total={len(rows)} lanes={dict(by_lane)} agents={dict(by_agent)}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
