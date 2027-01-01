#!/usr/bin/env python3
"""Leg F regeneration of momentum-001-v2-final (2026-12-24).

Applies adversarial re-check fixes F1/F3/F4 to the batch in place:
- F3: mechanism.holdout_status='undeclared_not_evaluable' +
  mechanism.family_id stamped into all 25 bodies (hashed by Foundry).
- F4: needs_precomputed_panel:<name> name prepended to
  operator_requirements where missing (validator parity with needs_operator).
- F1: manifest sidecars scrubbed to public-safe volatile metadata
  (allowlist below); internal notes (overlap checks, internal file paths,
  ingested_by, leg-internal verdicts) stay only in the local sidecar.json,
  which this script does not modify. Adjudication text referencing the
  internal adjudication file is reworded to a public-safe citation.
- supersedes becomes structured {batch_id, manifest_digest} (no internal
  path), per CONVENTION-V2 §8.
Then rebuilds the manifest (new content-addressed filename; old manifest
file removed) and syncs candidates + manifest into pr-tree. Idempotent:
re-running produces byte-identical outputs.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]  # hidden_files/
sys.path.insert(0, str(BASE / "tools"))
import convention_v2 as cv2

# Public-safe volatile metadata kept in the published manifest sidecars.
# Everything else in sidecar.json is internal process notes and stays local.
PUBLIC_SIDECAR_KEYS = ("lane", "retrieved_at", "v2_audit_date",
                       "mechanism_translation_original",
                       "variant_note_original")
LEGACY_BUNDLE_MANIFEST_DIGEST = (
    "21ef5bf3a009ef9281c63fdad52a712993e46b031ba0f48b84f8be4b2736d222")


def scrub_adjudication(adj):
    if not isinstance(adj, dict):
        return adj
    out = {}
    for k, v in adj.items():
        if isinstance(v, str):
            v = v.replace("adjudication-2026-12-24 item",
                          "retro-adjudication (2026-12-24) item")
            v = v.replace("the 2026-12-24 adjudication file",
                          "the 2026-12-24 retro-adjudication")
        out[k] = v
    return out


def main():
    cand_dir = HERE / "candidates"
    old_manifests = sorted(HERE.glob("manifest-momentum-001-*.json"))
    assert len(old_manifests) == 1, old_manifests
    old = json.loads(old_manifests[0].read_text())
    adjudications = {e["slug"]: scrub_adjudication(e["adjudication"])
                     for e in old["candidates"]}
    local_sidecars = json.loads((HERE / "sidecar.json").read_text())

    entries, public_sidecars = [], {}
    for path in sorted(cand_dir.glob("*.json")):
        slug = path.stem
        body = json.loads(path.read_text())
        mech = body["mechanism"]
        mech["holdout_status"] = cv2.HOLDOUT_STATUS_UNDECLARED
        mech["family_id"] = cv2.FAMILY_ID
        status = mech.get("executability_status", "")
        if status.startswith("needs_precomputed_panel:"):
            panel = status.split(":", 1)[1]
            reqs = mech.setdefault("operator_requirements", [])
            if panel not in reqs:
                reqs.insert(0, panel)
        raw = (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()
        path.write_bytes(raw)
        result = cv2.validate_v2(body, mode="new")
        assert not result["errors"], (slug, result["errors"])
        entries.append(cv2.manifest_entry(
            slug, path.name, raw, body,
            adjudication=adjudications[slug]))
        public_sidecars[slug] = {
            k: local_sidecars[slug][k] for k in PUBLIC_SIDECAR_KEYS
            if local_sidecars[slug].get(k) is not None}

    entries.sort(key=lambda e: e["slug"])
    manifest = cv2.build_manifest(
        "momentum-001", entries, sidecars=public_sidecars,
        supersedes={"batch_id": "momentum-001-legacy-bundle",
                    "manifest_digest": LEGACY_BUNDLE_MANIFEST_DIGEST},
        created_date="2026-12-24")
    # Preserve the honest corpus/batch counts from the sealed manifest,
    # recomputed where they describe this batch.
    manifest["counts"] = {
        "candidates": len(entries),
        "distinct_because": sum(1 for e in entries
                                if (e["adjudication"] or {}).get(
                                    "distinct_because")),
        "variant_of": sum(1 for e in entries
                          if (e["adjudication"] or {}).get("variant_of")),
        "executable_now": sum(1 for e in entries
                              if e["executability_status"]
                              == "executable_now"),
        "needs_operator": sum(1 for e in entries
                              if e["executability_status"].startswith(
                                  "needs_operator:")),
        "needs_precomputed_panel": sum(
            1 for e in entries if e["executability_status"].startswith(
                "needs_precomputed_panel:")),
        "data_status_needs_evidence": sum(
            1 for e in entries if e["data_status"] == "needs_evidence"),
        "data_status_evidence_claimed": sum(
            1 for e in entries if e["data_status"] == "evidence_claimed"),
        "evaluable": sum(1 for e in entries if e["evaluable"]),
        "corpus_reporting": old["counts"]["corpus_reporting"],
    }
    manifest["manifest_digest"] = cv2.manifest_digest(manifest)
    fname = cv2.content_addressed_manifest_filename("momentum-001", manifest)
    raw_manifest = (json.dumps(manifest, indent=2, sort_keys=True)
                    + "\n").encode()
    (HERE / fname).write_bytes(raw_manifest)
    for old_path in old_manifests:
        if old_path.name != fname:
            old_path.unlink()

    # Sync pr-tree momentum dir (candidates + manifest byte-identical).
    pr_momentum = HERE / "pr-tree/studies/ascendancy-intake/momentum"
    for stale in pr_momentum.glob("manifest-momentum-001-*.json"):
        if stale.name != fname:
            stale.unlink()
    for path in sorted(cand_dir.glob("*.json")):
        (pr_momentum / path.name).write_bytes(path.read_bytes())
    (pr_momentum / fname).write_bytes(raw_manifest)
    print(fname)
    print(manifest["manifest_digest"])
    print(json.dumps(manifest["counts"], sort_keys=True))


if __name__ == "__main__":
    main()
