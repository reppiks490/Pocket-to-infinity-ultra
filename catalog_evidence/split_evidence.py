"""Compare one byte stream with a declared historical part size, without unpacking it."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from source import ARCHIVE_SHA, CHUNK, FILE, PART_COUNT, PART_SIZE, Refusal, ordinary, require

FORMATS = {"snapshot-legacy": (1992294400, 3), "501": (PART_SIZE, 4)}


def compare(archive, manifest, chunk_bytes, digits, expected=ARCHIVE_SHA):
    with ordinary(manifest, 1024 * 1024) as handle:
        raw = handle.read()
    index = {}
    for line in raw.decode("ascii").splitlines():
        m = re.fullmatch(r"([a-f0-9]{64})[ \t]+\*?("+re.escape(FILE)+
                         r"(?:\.part[0-9]{"+str(digits)+r"})?)", line)
        require(m and m[2] not in index, "unexpected or duplicate split record")
        index[m[2]] = m[1]
    require(index.pop(FILE, None) == expected, "manifest refers to another archive")
    whole = hashlib.sha256()
    results = []
    with ordinary(archive, PART_COUNT*PART_SIZE) as handle:
        while True:
            part = hashlib.sha256()
            size = 0
            while size < chunk_bytes:
                block = handle.read(min(chunk_bytes-size, CHUNK))
                if not block:
                    break
                whole.update(block)
                part.update(block)
                size += len(block)
            if size == 0:
                break
            i = len(results)
            require(i < 10000, "too many segments")
            name = f"{FILE}.part{i:0{digits}d}"
            wanted = index.pop(name, None)
            state = "not_listed" if not wanted else "match" if wanted == part.hexdigest() else "mismatch"
            results.append({"segment": i, "size": size, "status": state})
    require(whole.hexdigest() == expected, "whole archive digest mismatch")
    return {"manifest_sha256": hashlib.sha256(raw).hexdigest(), "slice_bytes": chunk_bytes,
            "whole_archive_sha256": expected, "matches_whole": True,
            "all_parts_match": not index and all(r["status"] == "match" for r in results),
            "unused_manifest_rows": len(index), "comparison": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--layout", choices=sorted(FORMATS), required=True)
    args = parser.parse_args()
    try:
        result = compare(args.snapshot, args.manifest, *FORMATS[args.layout])
        print(json.dumps(result, sort_keys=True, indent=2))
        return 0 if result["all_parts_match"] else 4
    except (OSError, ValueError, Refusal):
        print("Manifest or archive refused. No result accepted.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
