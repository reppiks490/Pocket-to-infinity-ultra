#!/usr/bin/env python3
"""Read-only Pocket catalog evidence, with no provider calls or entrypoint dispatch."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from source import Refusal, local_catalog, snapshot
from reconcile import audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--catalog", type=Path, help="Quiescent index/catalog.sqlite")
    src.add_argument("--snapshot", type=Path, help="Reassembled snapshot-20261230T021838Z .tar.zst")
    parser.add_argument("--sums", type=Path, help="Additionally verify 501 chunk digests with --snapshot")
    parser.add_argument("--expect-board", action="store_true", help="Fail on any board component drift")
    parser.add_argument("--review-ids", action="store_true", help="List up to 100 numerical IDs per review category, never row contents")
    args = parser.parse_args()
    if args.sums and not args.snapshot:
        parser.error("--sums requires --snapshot")
    try:
        raw, receipt = (snapshot(args.snapshot, args.sums) if args.snapshot else local_catalog(args.catalog))
        result = audit(raw, receipt, args.review_ids)
        result["reader"] = {p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
                            for p in ("source.py", "reconcile.py", "audit.py", "history.json", "frontier.py")}
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
        if result["identity_status"] != "reconciled":
            return 3
        if args.expect_board and any(result["board_comparison"]["delta"].values()):
            return 4
        return 0
    except Refusal as exc:
        error = str(exc)
    except (OSError, ValueError, EOFError, sqlite3.Error, subprocess.SubprocessError, tarfile.TarError):
        error = "source, decoder or catalog unavailable"
    print(json.dumps({"status": "refused", "reason": error, "registry_changes": 0, "dispatched": 0}),
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
