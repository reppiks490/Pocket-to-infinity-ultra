#!/usr/bin/env python3
"""Whole-batch preflight for an ASCENDANCY intake batch (stdlib only).

Implements the revised intake convention (2026-12-15, comment 7747951522):
- Slug is a readable label only, never a ledger key.
- Three distinct identity fields per candidate, all recomputed, none trusted
  as supplied: file_digest (sha256 of exact file bytes),
  foundry_candidate_id (recomputed via Foundry's normalize_candidate
  derivation), research_fingerprint (versioned "rfp-v1:<hash>").
- Batch/path metadata lives in the manifest only, outside candidate bodies.
- Immutable per-batch manifest; corrections ship as a new batch.
- Preflight validates the whole batch before any writes: all-or-nothing.

Foundry candidate_id replication: copied logic-for-logic from
reppiks490/Icarus icarus_engine/ascendancy/foundry.py normalize_candidate
(fetched read-only 2026-12-24, file blob SHA
5db685aba37270376be116480d9ea8cbe0df30b8). candidate_id =
sha256(canonical JSON of the normalized semantic body), where canonical JSON
is json.dumps(sort_keys=True, separators=(",", ":"), allow_nan=False).
Assumption stated explicitly: if Foundry's normalize_candidate changes after
that fetch, recomputed IDs here may diverge and this file must be re-synced;
the manifest records the derivation source so divergence is detectable.

Four offline cases (revised convention point 6), exercised by --self-test:
  (a) same slug, different contents -> conflict, batch rejected
  (b) renamed/repackaged same idea -> flagged via research fingerprint
  (c) exact batch replay -> no-op
  (d) altered bytes or mismatched declared ID -> batch rejected

Usage:
  preflight.py <manifest.json> <candidates_dir> [--existing existing.json]
  preflight.py --self-test <manifest.json> <candidates_dir>

--existing: JSON list of already-registered manifest entries (dicts with
slug/file_digest/foundry_candidate_id/research_fingerprint), used for the
conflict / repackaged / replay checks. Default: empty ledger.

Exit codes: 0 = pass or no-op replay, 1 = rejected, 2 = usage/IO error.
This script never writes anything and grants no authority.
"""
import hashlib
import json
import math
import re
import sys
from pathlib import Path

SCHEMA_VERSION = "icarus-ascendancy-candidate-v1"
ORIGINS = {"native_residual", "native_subsystem", "foreign_lens",
           "public_research", "generated_math", "architecture_mutation",
           "dreamstate", "human", "hybrid"}
EVIDENCE_CLASSES = {"observed", "derived", "reconstructed", "inferred",
                    "unavailable"}
_SHA40 = re.compile(r"^[0-9a-f]{40}$")
_SHA64 = re.compile(r"^[0-9a-f]{64}$")
# Batch/path/identity metadata that must NOT appear in a candidate body.
FORBIDDEN_BODY_KEYS = {"batch", "batch_id", "lane", "file", "path", "slug",
                       "file_digest", "foundry_candidate_id", "candidate_id",
                       "research_fingerprint"}
RFP_VERSION = "rfp-v1"


# --- Foundry normalize_candidate replication (see module docstring) ---
def _text(value, name, limit=1000):
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    out = value.strip()
    if not out:
        raise ValueError(f"{name} is required")
    if len(out) > limit:
        raise ValueError(f"{name} exceeds {limit} characters")
    return out


def _json(value, name, max_bytes=131072):
    try:
        raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         allow_nan=False)
    except (TypeError, ValueError) as ex:
        raise ValueError(f"{name} must be finite JSON") from ex
    if len(raw.encode("utf-8")) > max_bytes:
        raise ValueError(f"{name} exceeds {max_bytes} bytes")
    return value


def _canonical(value, name="value"):
    _json(value, name)
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      allow_nan=False)


def _hash(value):
    return hashlib.sha256(_canonical(value, "hash input").encode("utf-8")).hexdigest()


def _git_sha(value):
    out = _text(value, "source_commit", 40).lower()
    if not _SHA40.fullmatch(out):
        raise ValueError("source_commit must be an exact 40-character Git SHA")
    return out


def _hash_id(value, name):
    out = _text(value, name, 64).lower()
    if not _SHA64.fullmatch(out):
        raise ValueError(f"{name} must be a 64-character hash")
    return out


def _positive_int(value, name, maximum):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < 1 or value > maximum:
        raise ValueError(f"{name} must be between 1 and {maximum}")
    return value


def _finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be finite")
    out = float(value)
    if not math.isfinite(out):
        raise ValueError(f"{name} must be finite")
    return out


def _normalize_evaluation_contract(value):
    if not isinstance(value, dict):
        raise ValueError("evaluation_contract must be an object")
    raw_objectives = value.get("objectives")
    if not isinstance(raw_objectives, list) or not raw_objectives:
        raise ValueError("evaluation_contract requires objectives")
    objectives, names = [], set()
    for raw in raw_objectives:
        if not isinstance(raw, dict):
            raise ValueError("evaluation objective must be an object")
        name = _text(raw.get("name"), "objective name", 96)
        direction = _text(raw.get("direction"), "objective direction", 8).lower()
        if direction not in {"max", "min"}:
            raise ValueError("objective direction must be max or min")
        if name in names:
            raise ValueError("duplicate evaluation objective")
        names.add(name)
        objectives.append({"name": name, "direction": direction})
    objectives.sort(key=lambda row: row["name"])
    raw_keys = value.get("descriptor_keys") or []
    if not isinstance(raw_keys, list):
        raise ValueError("descriptor_keys must be a list")
    descriptor_keys = sorted({_text(x, "descriptor key", 96) for x in raw_keys})
    if value.get("protected_holdout_required") is not True:
        raise ValueError("evaluation_contract must require a protected holdout")
    contract = {"objectives": objectives, "descriptor_keys": descriptor_keys,
                "protected_holdout_required": True}
    contract["contract_hash"] = _hash(contract)
    return contract


def _normalize_budget(value):
    if not isinstance(value, dict):
        raise ValueError("resource_budget must be an object")
    max_evaluations = _positive_int(value.get("max_evaluations"),
                                    "max_evaluations", 10_000_000)
    max_wall_seconds = _positive_int(value.get("max_wall_seconds"),
                                     "max_wall_seconds", 31_536_000)
    max_cost_units = _finite(value.get("max_cost_units"), "max_cost_units")
    if max_cost_units < 0.0 or max_cost_units > 1_000_000_000.0:
        raise ValueError("max_cost_units is outside the supported range")
    return {"max_evaluations": max_evaluations,
            "max_wall_seconds": max_wall_seconds,
            "max_cost_units": max_cost_units}


def _normalize_observation(value):
    if not isinstance(value, dict):
        raise ValueError("required observation must be an object")
    name = _text(value.get("name"), "observation name", 160)
    if value.get("evidence_class") is None:
        raise ValueError("required observation evidence_class is required")
    evidence_class = _text(value.get("evidence_class"), "evidence_class", 40).lower()
    if evidence_class not in EVIDENCE_CLASSES:
        raise ValueError("unsupported evidence_class")
    row = {"name": name, "evidence_class": evidence_class,
           "usable_for_confirmation": evidence_class != "unavailable"}
    if value.get("provider") is not None:
        row["provider"] = _text(value.get("provider"), "observation provider", 160)
    if value.get("details") is not None:
        row["details"] = _json(
            dict(value["details"]) if isinstance(value["details"], dict)
            else value["details"], "observation details", 32768)
    return row


def normalize_candidate(body):
    """Replicates Foundry normalize_candidate; returns semantic body incl. candidate_id."""
    if not isinstance(body, dict):
        raise ValueError("candidate must be an object")
    for key in ("execution_authorized", "production_decision_authorized",
                "broker_authority"):
        if body.get(key) not in (None, False):
            raise ValueError("candidate authority escalation is forbidden")
    origin = _text(body.get("origin"), "origin", 64).lower()
    if origin not in ORIGINS:
        raise ValueError("unsupported candidate origin")
    source_repo = _text(body.get("source_repo"), "source_repo", 180)
    source_commit = _git_sha(body.get("source_commit"))
    title = _text(body.get("title"), "title", 240)
    hypothesis = _text(body.get("hypothesis"), "hypothesis", 4000)
    mechanism = body.get("mechanism")
    if not isinstance(mechanism, dict) or not mechanism:
        raise ValueError("mechanism must be a non-empty object")
    mechanism = dict(mechanism)
    _json(mechanism, "mechanism", 65536)
    expected_advantage = body.get("expected_advantage")
    if not isinstance(expected_advantage, dict) or not expected_advantage:
        raise ValueError("expected_advantage must be a non-empty object")
    expected_advantage = dict(expected_advantage)
    _json(expected_advantage, "expected_advantage", 32768)
    raw_obs = body.get("required_observations")
    if not isinstance(raw_obs, list) or not raw_obs:
        raise ValueError("candidate requires required_observations")
    observations = [_normalize_observation(x) for x in raw_obs]
    names = [row["name"] for row in observations]
    if len(names) != len(set(names)):
        raise ValueError("duplicate required observation")
    observations.sort(key=lambda row: row["name"])
    raw_falsifiers = body.get("falsifiers")
    if not isinstance(raw_falsifiers, list) or not raw_falsifiers:
        raise ValueError("candidate requires at least one falsifier")
    falsifiers = sorted({_text(x, "falsifier", 1000) for x in raw_falsifiers})
    raw_parents = body.get("parent_candidate_ids") or []
    if not isinstance(raw_parents, list):
        raise ValueError("parent_candidate_ids must be a list")
    parent_candidate_ids = sorted({_hash_id(x, "parent_candidate_id")
                                   for x in raw_parents})
    raw_genomes = body.get("parent_genome_ids") or []
    if not isinstance(raw_genomes, list):
        raise ValueError("parent_genome_ids must be a list")
    parent_genome_ids = sorted({_hash_id(x, "parent_genome_id")
                                for x in raw_genomes})
    evaluation_contract = _normalize_evaluation_contract(
        body.get("evaluation_contract"))
    resource_budget = _normalize_budget(body.get("resource_budget"))
    metadata_value = body.get("metadata") or {}
    if not isinstance(metadata_value, dict):
        raise ValueError("metadata must be an object")
    metadata = dict(metadata_value)
    _json(metadata, "metadata", 65536)
    semantic = {
        "schema_version": SCHEMA_VERSION,
        "origin": origin,
        "source_repo": source_repo,
        "source_commit": source_commit,
        "title": title,
        "hypothesis": hypothesis,
        "mechanism": mechanism,
        "expected_advantage": expected_advantage,
        "required_observations": observations,
        "falsifiers": falsifiers,
        "parent_candidate_ids": parent_candidate_ids,
        "parent_genome_ids": parent_genome_ids,
        "evaluation_contract": evaluation_contract,
        "resource_budget": resource_budget,
        "metadata": metadata,
        "stage": "PROPOSED",
        "execution_authorized": False,
        "production_decision_authorized": False,
        "broker_authority": False,
    }
    semantic["candidate_id"] = _hash(semantic)
    return semantic


def foundry_candidate_id(body):
    return normalize_candidate(body)["candidate_id"]


def research_fingerprint(body):
    """rfp-v1: sha256 of canonical mechanism core (matches intake_tools.fingerprint)."""
    mech = body.get("mechanism", {}) if isinstance(body, dict) else {}
    core = {k: mech.get(k) for k in
            ("family", "market", "timeframe", "direction", "entry_rule_type",
             "exit_rule_type", "key_parameters_bucketed")}
    canon = json.dumps(core, sort_keys=True, separators=(",", ":"), default=str)
    return f"{RFP_VERSION}:{hashlib.sha256(canon.encode()).hexdigest()}"


def file_digest(raw_bytes):
    return hashlib.sha256(raw_bytes).hexdigest()


# --- Whole-batch preflight (all-or-nothing, no writes) ---
def preflight(manifest, candidates_dir, existing=None):
    """Returns dict: status pass|no_op|rejected, errors[], flags[], checked int."""
    errors, flags = [], []
    existing = existing or []
    entries = manifest.get("candidates")
    if not isinstance(entries, list) or not entries:
        return {"status": "rejected", "errors": ["manifest.candidates missing/empty"],
                "flags": [], "checked": 0}
    if manifest.get("execution_authorized") not in (None, False):
        errors.append("manifest execution_authorized must be false")
    declared_count = (manifest.get("counts") or {}).get("candidates")
    if declared_count is not None and declared_count != len(entries):
        errors.append(f"manifest counts.candidates={declared_count} != {len(entries)} entries")

    seen = {"slug": {}, "file_digest": {}, "foundry_candidate_id": {},
            "research_fingerprint": {}}
    recomputed = []
    for entry in entries:
        slug = entry.get("slug")
        fname = entry.get("file") or f"{slug}.json"
        path = Path(candidates_dir) / Path(fname).name
        if not path.is_file():
            errors.append(f"{slug}: candidate file missing: {path}")
            continue
        raw = path.read_bytes()
        digest = file_digest(raw)
        try:
            body = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as ex:
            errors.append(f"{slug}: invalid JSON: {ex}")
            continue
        bad_keys = FORBIDDEN_BODY_KEYS & set(body)
        if bad_keys:
            errors.append(f"{slug}: batch/path metadata inside candidate body: "
                          f"{sorted(bad_keys)}")
        try:
            cid = foundry_candidate_id(body)
        except ValueError as ex:
            errors.append(f"{slug}: Foundry normalize_candidate failed: {ex}")
            continue
        rfp = research_fingerprint(body)
        # Case (d): altered bytes or mismatched declared ID -> rejected.
        if entry.get("file_digest") != digest:
            errors.append(f"{slug}: file_digest mismatch (altered bytes?) "
                          f"declared={entry.get('file_digest')} recomputed={digest}")
        if entry.get("foundry_candidate_id") != cid:
            errors.append(f"{slug}: foundry_candidate_id mismatch "
                          f"declared={entry.get('foundry_candidate_id')} recomputed={cid}")
        if entry.get("research_fingerprint") != rfp:
            errors.append(f"{slug}: research_fingerprint mismatch "
                          f"declared={entry.get('research_fingerprint')} recomputed={rfp}")
        if entry.get("research_fingerprint_version") not in (None, RFP_VERSION):
            errors.append(f"{slug}: unsupported research_fingerprint_version "
                          f"{entry.get('research_fingerprint_version')}")
        rec = {"slug": slug, "file_digest": digest,
               "foundry_candidate_id": cid, "research_fingerprint": rfp}
        recomputed.append(rec)
        for field in seen:
            val = rec[field]
            if val in seen[field]:
                if field == "research_fingerprint":
                    flags.append(f"repackaged/duplicate idea in batch: {slug} and "
                                 f"{seen[field][val]} share {rfp}")
                    errors.append(f"{slug}: duplicate research_fingerprint in batch "
                                  f"(also {seen[field][val]})")
                else:
                    errors.append(f"{slug}: duplicate {field} in batch "
                                  f"(also {seen[field][val]})")
            seen[field][val] = slug

    # Cross-check against existing ledger entries.
    ex_by_slug = {e.get("slug"): e for e in existing}
    ex_by_cid = {e.get("foundry_candidate_id"): e for e in existing}
    ex_by_rfp = {e.get("research_fingerprint"): e for e in existing}
    replay = bool(recomputed) and all(
        r["foundry_candidate_id"] in ex_by_cid
        and ex_by_cid[r["foundry_candidate_id"]].get("file_digest") == r["file_digest"]
        for r in recomputed) and len(recomputed) == len(entries)
    if not replay:
        for r in recomputed:
            # Case (a): same slug, different contents -> conflict.
            prior = ex_by_slug.get(r["slug"])
            if prior and prior.get("file_digest") != r["file_digest"]:
                errors.append(f"{r['slug']}: slug conflict, different contents "
                              f"already registered")
            # Case (b): renamed/repackaged same idea -> flagged via rfp.
            prior_rfp = ex_by_rfp.get(r["research_fingerprint"])
            if prior_rfp and prior_rfp.get("foundry_candidate_id") != r["foundry_candidate_id"]:
                flags.append(f"repackaged idea flagged: {r['slug']} shares "
                             f"{r['research_fingerprint']} with existing "
                             f"{prior_rfp.get('slug')}")
                errors.append(f"{r['slug']}: research_fingerprint already registered "
                              f"under {prior_rfp.get('slug')} (flagged for review)")
            prior_cid = ex_by_cid.get(r["foundry_candidate_id"])
            if prior_cid and prior_cid.get("file_digest") != r["file_digest"]:
                errors.append(f"{r['slug']}: candidate_id already registered with "
                              f"different file bytes")

    if errors:
        status = "rejected"
    elif replay:
        status = "no_op"  # Case (c): exact batch replay.
    else:
        status = "pass"
    return {"status": status, "errors": errors, "flags": flags,
            "checked": len(recomputed)}


def self_test(manifest, candidates_dir):
    """Exercise the four offline cases in memory; returns list of (case, ok, detail)."""
    import copy
    results = []
    base = preflight(manifest, candidates_dir)
    results.append(("valid batch passes", base["status"] == "pass",
                    f"status={base['status']} checked={base['checked']}"))
    entries = manifest["candidates"]
    # (a) same slug, different contents already registered
    fake_existing = [dict(entries[0], file_digest="0" * 64,
                          foundry_candidate_id="1" * 64,
                          research_fingerprint=f"{RFP_VERSION}:{'2' * 64}")]
    r = preflight(manifest, candidates_dir, existing=fake_existing)
    results.append(("(a) same slug different contents rejected",
                    r["status"] == "rejected" and any("slug conflict" in e for e in r["errors"]),
                    f"status={r['status']}"))
    # (b) renamed/repackaged same idea flagged via research fingerprint
    fake_existing = [dict(entries[0], slug="renamed-copy",
                          foundry_candidate_id="3" * 64)]
    r = preflight(manifest, candidates_dir, existing=fake_existing)
    results.append(("(b) repackaged same idea flagged",
                    r["status"] == "rejected" and bool(r["flags"]),
                    f"status={r['status']} flags={len(r['flags'])}"))
    # (c) exact batch replay -> no-op
    r = preflight(manifest, candidates_dir, existing=copy.deepcopy(entries))
    results.append(("(c) exact batch replay is no-op",
                    r["status"] == "no_op", f"status={r['status']}"))
    # (d) altered bytes / mismatched declared ID -> rejected
    tampered = copy.deepcopy(manifest)
    tampered["candidates"][0]["file_digest"] = "f" * 64
    r1 = preflight(tampered, candidates_dir)
    tampered2 = copy.deepcopy(manifest)
    tampered2["candidates"][0]["foundry_candidate_id"] = "e" * 64
    r2 = preflight(tampered2, candidates_dir)
    results.append(("(d) altered bytes / mismatched declared ID rejected",
                    r1["status"] == "rejected" and r2["status"] == "rejected",
                    f"digest_case={r1['status']} id_case={r2['status']}"))
    return results


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        print(__doc__)
        return 2
    manifest = json.loads(Path(args[0]).read_text())
    if "--self-test" in argv:
        ok = True
        for name, passed, detail in self_test(manifest, args[1]):
            print(f"{'PASS' if passed else 'FAIL'} {name} ({detail})")
            ok = ok and passed
        return 0 if ok else 1
    existing = []
    if "--existing" in argv:
        existing = json.loads(Path(argv[argv.index("--existing") + 1]).read_text())
    result = preflight(manifest, args[1], existing=existing)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in ("pass", "no_op") else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
