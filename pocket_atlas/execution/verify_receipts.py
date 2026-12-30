#!/usr/bin/env python3
"""Verify a saved Atlas execution ledger and its result files without running routes."""
from pathlib import Path
import argparse
import json
import sys
import uuid

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from adapter import canonical, sha


def verify(directory, expected_head=None):
    directory = Path(directory).resolve(strict=True)
    head = "0" * 64
    seen = set()
    successes = 0
    with (directory / "receipts.jsonl").open(encoding="utf-8") as ledger:
        for line_number, line in enumerate(ledger, start=1):
            try:
                receipt = json.loads(line)
                identity = receipt["request_id"]
                if str(uuid.UUID(identity)) != identity or identity in seen:
                    raise ValueError("invalid or duplicate request ID")
                seen.add(identity)
                previous = receipt["previous_receipt_sha256"]
                declared_hash = receipt.pop("receipt_sha256")
                if previous != head or declared_hash != sha(canonical(receipt)):
                    raise ValueError("receipt chain or digest differs")
                head = declared_hash
                if receipt["status"] == "EXECUTED":
                    relative = f"results/{identity}.json"
                    if receipt["result_file"] != relative:
                        raise ValueError("result path differs from request ID")
                    result = directory / relative
                    if result.resolve(strict=True) != result:
                        raise ValueError("result resolves through a link")
                    raw = result.read_bytes().removesuffix(b"\n")
                    if sha(raw) != receipt["result_sha256"]:
                        raise ValueError("result digest differs")
                    successes += 1
                elif "result_file" in receipt:
                    raise ValueError("unsuccessful receipt refers to a result")
            except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
                raise ValueError(f"ledger line {line_number}: {exc}") from exc
    if not seen:
        raise ValueError("ledger is empty")
    if expected_head is not None and head != expected_head:
        raise ValueError("ledger head differs from the supplied checksum")
    return {"receipts": len(seen), "executed": successes, "head_sha256": head}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--expected-head")
    args = parser.parse_args()
    try:
        result = verify(args.directory, args.expected_head)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Verification failed: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
