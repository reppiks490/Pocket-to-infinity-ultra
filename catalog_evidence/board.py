"""Distill only non-sensitive board facts from four pinned UTF-8 reports."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath

BASE = "77c4ba44d5de3d51e726cb699d94aca207732b96"
PINS = {
    "phase3-frontier-wave2-manifest.json": "56aaa45b9c81bbf0ff1d4c7efd84409e6ea46d67dbae7bc2a93644ce47491001",
    "wave-u2-laneA.json": "3ec9b631b75c8135360b410a8ec60a292898e3ce3cf10e7b0ccedd773cf1916b",
    "wave-u2-laneB.json": "fe86084fd5f9db83a7319073084fba89bbe37daed2a91a6d23cf799893db46a4",
    "wave-u2-laneC.json": "314583379112a329fd0098115b3c9491cf84358b341b3b547efa745dd9f389ac",
}


def read(root, name):
    path = root / name
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError("unknown report")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[name]:
        raise ValueError("unexpected report revision")
    return json.loads(data)


def compile_board(root):
    frontier = read(root, "phase3-frontier-wave2-manifest.json")
    keys, manifests = {}, {}
    for row in frontier["results"]:
        path = PurePosixPath(row["path"])
        if path.parts[-4:-1] != ("references", "installed", "frontier"):
            raise ValueError("unexpected data layout")
        keys[str(row["idx"])] = hashlib.sha256(path.name.encode()).hexdigest()
        manifests[str(row["idx"])] = {"file_count": row["file_count"], "manifest_sha256": row["manifest_sha256"]}
    if set(map(int, keys)) != set(range(9347, 9377)) or len(set(keys.values())) != 30:
        raise ValueError("duplicate or missing identity")
    jobs = [r for lane in "ABC" for r in read(root, "wave-u2-lane"+lane+".json")]
    if len({r["artifact"] for r in jobs}) != len(jobs):
        raise ValueError("ambiguous activation receipts")
    # Reported counts from reports/REPORT-ACTIVATION-WAVE-U2.md, EXECUTED.
    # The communication is aggregate. It does not specify a full row mapping.
    weights = [73, 9, 5, 3, 2, 2, 2, 2]
    passed = sum(r["status"] == "pass" for r in jobs)
    return {"source_commit": BASE, "source_reports": PINS,
            "frontier_wave_2": {"directory_keys": keys, "manifests": manifests, "before": frontier["pocket_before"],
                                "after": frontier["pocket_after"], "reported_bytes": frontier["cumulative_bytes"]},
            "u2": {"lane_job_states": dict(Counter(r["status"] for r in jobs)),
                   "reported_sandboxed_pass": sum(r["status"] == "pass" and bool(r["smoke_sandboxed"])
                                                  for r in jobs),
                   "reported_record_multiplicities": weights + [1] * (passed-len(weights)),
                   "reported_flips": sum(weights) + passed - len(weights)}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ultra", type=Path, help="ultra directory in the matching source checkout")
    args = parser.parse_args()
    try:
        print(json.dumps(compile_board(args.ultra), indent=2, sort_keys=True))
    except (OSError, ValueError):
        raise SystemExit("Use the four pinned historical JSON reports.") from None
