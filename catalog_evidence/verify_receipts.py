"""Recheck the included historical evidence without the large distribution."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from source import ARCHIVE_SHA, PART_SIZE, PART_COUNT, Refusal, board_history, read_manifest, require


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(folder):
    entries = read_manifest(folder / "SHA256SUMS.501")
    read = lambda p: json.loads((folder / p).read_bytes())
    doc = read("snapshot.json")
    for script in ("source.py", "reconcile.py", "audit.py", "history.json", "frontier.py"):
        require(sha(HERE / script) == doc["reader"][script], "source drift")
    src, seen, rev = doc["source"], doc["observed"], doc["board_comparison"]
    receipt = read("download-readback.json")
    require(src["sha256"] == receipt["sha256"] == ARCHIVE_SHA and receipt["per_part_readback"] and
            src["canonical_sums_sha256"] == sha(folder / "SHA256SUMS.501") and
            len(entries) == src["compared_slices"] == PART_COUNT == receipt["parts"] and
            receipt["bytes"] == src["compressed_bytes"] == (PART_COUNT-1)*PART_SIZE+src["final_slice_bytes"],
            "archive evidence drift")
    records = doc["tables"]["records"]["rows"]
    references = seen["unambiguous_references"]
    require(records == sum(seen["record_kinds"].values()) == 9346 and
            references == sum(seen["matched_reference_status"].values()) == 8346 and
            doc["identity_status"] == "reconciled", "count drift")
    active = seen["matched_invocable_components"]
    require(sum(active.values()) == seen["declared_total"] == 1847 and
            records - rev["expected"]["records"] == rev["delta"]["records"] == -30 and
            active["declared_active"] - rev["expected"]["declared_active"] ==
            rev["delta"]["declared_total"] == -board_history()["u2"]["reported_flips"],
            "activation reconciliation drift")
    tests = src["worktree_check"]["records"]
    require(len(tests) == len({t["id"] for t in tests}) == 30 and
            sum(t["comparison"] == "matched_regular_files" for t in tests) == 16 and
            sum(t["comparison"] == "no_regular_files" for t in tests) == 8 and
            sum(t["comparison"] == "different_file_count" for t in tests) == 6 and
            sum(t["regular_files"] for t in tests if t["comparison"] == "matched_regular_files") == 69810,
            "manifest comparison drift")
    old = read("legacy-split.json")
    require(sha(folder / "original.SHA256SUMS") == old["manifest_sha256"] and
            old["matches_whole"] and not old["all_parts_match"] and
            sum(s["size"] for s in old["comparison"]) == receipt["bytes"] and
            [s["status"] for s in old["comparison"]] == ["mismatch"]*13 + ["not_listed"],
            "legacy evidence drift")
    require(doc["execution"]["dispatched"] == doc["execution"]["activations"] ==
            doc["execution"]["registry_changes"] == 0, "unexpected effect")
    return {"receipt_consistency": True, "raw_archive_rechecked": False,
            "snapshot_records": records, "snapshot_declarations": sum(active.values()),
            "legacy_slices_usable": False, "invocations": 0}


if __name__ == "__main__":
    try:
        print(json.dumps(verify(HERE.parent / "reports" / "catalog-evidence"), indent=2))
    except (ValueError, KeyError, TypeError, OSError, Refusal):
        raise SystemExit("Historical evidence refused.") from None
